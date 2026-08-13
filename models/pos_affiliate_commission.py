# -*- coding: utf-8 -*-
#
#################################################################################
# Author      : Weblytic Labs Pvt. Ltd. (<https://store.weblyticlabs.com/>)
# Copyright(c): 2023-Present Weblytic Labs Pvt. Ltd.
# All Rights Reserved.
#
#
# This program is copyright property of the author mentioned above.
# You can`t redistribute it and/or modify it.
##################################################################################
import logging
import math
from datetime import date

from psycopg2 import IntegrityError

from odoo import _, fields, models, api
from odoo.exceptions import UserError
from odoo.tools import mute_logger
from dateutil.relativedelta import relativedelta

_logger = logging.getLogger(__name__)


class PosAffiliateCommission(models.Model):
    _name = "pos.affiliate.commission"
    _description = "Pos Affiliate Commission"

    name = fields.Char(
        default="New",
        readonly=True,
        copy=False,
    )

    affiliate_id = fields.Many2one(
        "pos.affiliate.partner",
        string="Affiliate",
        required=True,
    )
    order_id = fields.Many2one("pos.order", string="Order Id")
    customer_id = fields.Many2one(
        "res.partner",
        string="Customer",
    )
    plan_id = fields.Many2one(
        "pos.affiliate.plan",
        string="Plan",
    )
    rule_id = fields.Many2one(
        "pos.affiliate.rule",
        string="Rule",
    )
    currency_id = fields.Many2one(
        "res.currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
    )
    sale_amount = fields.Monetary(
        string="Sale Amount",
        currency_field="currency_id",
        required=True,
    )

    commission_amount = fields.Monetary(
        string="Commission Amount",
        currency_field="currency_id",
        required=True,
    )
    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("active", "Active"),
        ],
        default="draft",
    )

    wallet_credited = fields.Boolean(
        string="Wallet Credited",
        default=False,
        copy=False,
        readonly=True,
    )

    wallet_balance = fields.Monetary(
        related="affiliate_id.wallet_balance",
        string="Wallet Balance",
        currency_field="currency_id",
    )

    def init(self):
        cr = self.env.cr

        cr.execute(
            """
            DELETE FROM pos_affiliate_commission
             WHERE id IN (
                SELECT id FROM (
                    SELECT id,
                           ROW_NUMBER() OVER (
                               PARTITION BY order_id, affiliate_id
                               ORDER BY wallet_credited DESC NULLS LAST, id ASC
                           ) AS rn
                      FROM pos_affiliate_commission
                     WHERE order_id IS NOT NULL
                       AND affiliate_id IS NOT NULL
                ) ranked
                WHERE rn > 1
             )
            """
        )
        cr.execute(
            """
            CREATE UNIQUE INDEX IF NOT EXISTS pos_affiliate_commission_order_affiliate_uniq
                ON pos_affiliate_commission (order_id, affiliate_id)
             WHERE order_id IS NOT NULL AND affiliate_id IS NOT NULL
            """
        )

    def action_view_wallet(self):
        self.ensure_one()
        return {
            'name': 'Wallet',
            'type': 'ir.actions.act_window',
            'res_model': 'pos.affiliate.wallet',
            'view_mode': 'list,form',
            'domain': [('affiliate_id', '=', self.affiliate_id.id)],
            'context': {'default_affiliate_id': self.affiliate_id.id},
        }

    # Sequence

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if not vals.get("name") or vals.get("name") == "New":
                vals["name"] = (
                        self.env["ir.sequence"].next_by_code(
                            "pos.affiliate.commission"
                        )
                        or "New"
                )

        records = super().create(vals_list)
        records.mapped('affiliate_id').sudo().process_affiliate_rewards()
        return records

    # State buttons

    def action_set_pending(self):
        for rec in self:
            rec.state = "pending"

    def action_set_approved(self):
        for rec in self:
            rec.state = "approved"

            method = (
                self.env["ir.config_parameter"].sudo().get_param(
                    "wbl_pos_affiliate.wallet_credit_method",
                    "manual",
                )
                or "manual"
            )

            if method == "automatic" or rec.plan_id.auto_wallet_credit:
                rec.action_set_active()

    def action_set_active(self):
        for rec in self:
            rec.state = "active"

            if not rec.wallet_credited:
                rec._credit_wallet()

    def action_credit_wallet(self):
        for rec in self:
            if rec.wallet_credited:
                continue
            if rec.state not in ("approved", "active"):
                raise UserError(
                    _("Only approved commissions can be credited to the wallet.")
                )

            rec.state = "active"
            rec._credit_wallet(raise_on_error=True)

    def action_set_draft(self):
        for rec in self:
            rec.state = "draft"

    def write(self, vals):
        res = super().write(vals)

        if "state" in vals:
            for rec in self:
                if rec.state != "active" and rec.wallet_credited:
                    rec._debit_wallet()

        return res

    def _credit_wallet(self, raise_on_error=False):
        wallet_model = self.env["pos.affiliate.wallet"]
        for rec in self:
            if rec.wallet_credited or rec.commission_amount <= 0:
                continue
            try:
                wallet = wallet_model._get_or_create_wallet(rec.affiliate_id)
                wallet.add_credit(
                    rec.commission_amount,
                    commission=rec,
                    order=rec.order_id,
                    reference=(rec.order_id.name or rec.name),
                )
                rec.wallet_credited = True
            except Exception as exc:
                _logger.exception(
                    "Failed to credit wallet for commission %s", rec.display_name
                )
                if raise_on_error:
                    raise UserError(
                        _("Failed to credit wallet: %s") % str(exc)
                    ) from exc

    def _debit_wallet(self):
        wallet_model = self.env["pos.affiliate.wallet"]
        for rec in self:
            if not rec.wallet_credited:
                continue
            try:
                wallet = wallet_model._get_or_create_wallet(rec.affiliate_id)
                wallet.add_debit(
                    rec.commission_amount,
                    commission=rec,
                    order=rec.order_id,
                    reference="Reversal - %s" % (rec.order_id.name or rec.name),
                )
                rec.wallet_credited = False
            except Exception:
                _logger.exception(
                    "Failed to debit wallet for commission %s", rec.display_name
                )

    @api.model
    def _get_existing_commission(self, order, affiliate):

        self.env.cr.execute(
            "SELECT pg_advisory_xact_lock(%s, %s)",
            (order.id, affiliate.id),
        )
        return self.search([
            ("order_id", "=", order.id),
            ("affiliate_id", "=", affiliate.id),
        ], limit=1)

    @api.model
    def _process_affiliate_commission(self, order):
        if not order.affiliate_ids:
            return False

        created_commissions = self.env["pos.affiliate.commission"]
        for affiliate in order.affiliate_ids:
            existing = self._get_existing_commission(order, affiliate)
            if existing:
                created_commissions |= existing
                continue

            require_approval = self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.require_affiliate_approval", "False") == "True"
            if require_approval and affiliate.state not in ("approved", "active"):
                continue

            plan = affiliate.plan_id
            if not plan:
                continue

            if not plan.is_active or plan.state not in ("active", "achieved"):
                continue

            today = fields.Date.context_today(self)
            if plan.start_date and plan.start_date > today:
                continue
            if plan.auto_expire and plan.end_date and plan.end_date < today:
                continue

            rule = self._find_matching_rule(order, affiliate, plan)

            plan_rules = self.env["pos.affiliate.rule"].search([
                ("plan_id", "=", plan.id),
                ("is_active", "=", True),
            ])

            if plan_rules and not rule:
                continue

            if rule and rule.new_customer_only and not self._is_new_customer(order):
                continue

            sale_amount = self._get_sale_amount(order, plan)
            commission_amount = self._compute_commission_amount(plan, sale_amount)
            if commission_amount <= 0:
                continue

            vals = {
                "affiliate_id": affiliate.id,
                "order_id": order.id,
                "customer_id": order.partner_id.id if order.partner_id else False,
                "plan_id": plan.id,
                "rule_id": rule.id if rule else False,
                "currency_id": order.currency_id.id or self.env.company.currency_id.id,
                "sale_amount": sale_amount,
                "commission_amount": commission_amount,
                "state": "pending",
            }

            try:
                with self.env.cr.savepoint(), mute_logger("odoo.sql_db"):
                    commission = self.create(vals)
            except IntegrityError:

                existing = self.search([
                    ("order_id", "=", order.id),
                    ("affiliate_id", "=", affiliate.id),
                ], limit=1)
                if existing:
                    created_commissions |= existing
                continue

            created_commissions |= commission

            self.env['affiliate.mail.helper']._send_notification(
                config_key='wbl_pos_affiliate.notify_affiliate_on_commission',
                template_xmlid='wbl_pos_affiliate.mail_template_commission_earned',
                record=commission,
                email_field='affiliate_id.email'
            )

            auto_approve_param = self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.auto_approve_commission", "False"
            )
            auto_approve = str(auto_approve_param).strip().lower() in ("true", "1")
            if auto_approve and not plan.approval_required:
                commission.action_set_approved()

        return created_commissions

    # Rule matching

    def _find_matching_rule(self, order, affiliate, plan):

        rules = self.env["pos.affiliate.rule"].search([
            ("plan_id", "=", plan.id),
            ("is_active", "=", True),
        ], order="sequence asc")

        for rule in rules:
            if self._rule_matches(rule, order, affiliate):
                return rule

        return self.env["pos.affiliate.rule"]

    def _is_new_customer(self, order):

        partner = order.partner_id
        if not partner:
            return False

        commercial = partner.commercial_partner_id or partner

        previous_pos_orders = self.env["pos.order"].search_count([
            ("partner_id", "child_of", commercial.id),
            ("id", "!=", order.id),
            ("state", "in", ("paid", "done", "invoiced")),
        ])
        if previous_pos_orders:
            return False

        if "sale.order" in self.env:
            previous_sale_orders = self.env["sale.order"].search_count([
                ("partner_id", "child_of", commercial.id),
                ("state", "in", ("sale", "done")),
            ])
            if previous_sale_orders:
                return False

        previous_commissions = self.search_count([
            ("customer_id", "child_of", commercial.id),
            ("order_id", "!=", order.id),
        ])
        if previous_commissions:
            return False

        return True

    def _rule_matches(self, rule, order, affiliate):
        partner = order.partner_id

        if rule.company_id and order.company_id and rule.company_id != order.company_id:
            return False

        if rule.affiliate_type and rule.affiliate_type != affiliate.affiliate_type:
            return False

        if rule.affiliate_level:

            if rule.affiliate_level not in affiliate.badge_ids:
                return False

        if rule.experience_months:
            if not affiliate.joining_date:
                return False
            min_join_date = fields.Date.context_today(self) - relativedelta(
                months=rule.experience_months
            )
            if affiliate.joining_date > min_join_date:
                return False

        if rule.customer_ids and (not partner or partner not in rule.customer_ids):
            return False

        if rule.customer_tag_ids:
            if not partner or not (partner.category_id & rule.customer_tag_ids):
                return False

        if rule.customer_country_ids:
            if not partner or partner.country_id not in rule.customer_country_ids:
                return False

        if rule.new_customer_only and not self._is_new_customer(order):
            return False

        if rule.minimum_target and order.amount_total < rule.minimum_target:
            return False

        if rule.minimum_wallet_balance and affiliate.wallet_balance < rule.minimum_wallet_balance:
            return False

        if rule.product_ids or rule.category_ids or rule.tag_ids:
            if not self._order_has_matching_line(order, rule):
                return False

        return True

    def _order_has_matching_line(self, order, rule):
        for line in order.lines:
            product = line.product_id
            if not product:
                continue

            if rule.product_ids and product in rule.product_ids:
                return True

            if rule.category_ids and product.categ_id in rule.category_ids:
                return True

            if rule.tag_ids:
                product_tags = (
                    product.all_product_tag_ids
                    if hasattr(product, "all_product_tag_ids")
                    else product.product_tag_ids
                )
                if product_tags & rule.tag_ids:
                    return True

        return False

    # Commission calculation

    def _get_sale_amount(self, order, plan):

        calculate_on = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.commission_calculation_base",
                                                                        "total")
        # fallback to plan if setting not strictly matching
        if not calculate_on:
            calculate_on = plan.calculate_on or "sales"

        if calculate_on in ("sales", "total"):
            return order.amount_total

        if calculate_on in ("untaxed amount", "untaxed", "subtotal"):
            return order.amount_total - order.amount_tax

        return order.amount_total

    def _compute_commission_amount(self, plan, sale_amount):
        commission_type = plan.commission_type or "percentage"

        if commission_type == "fixed":
            amount = plan.fixed_amount
        elif commission_type == "hybrid":
            amount = (sale_amount * (plan.percentage or 0.0) / 100.0) + (plan.fixed_amount or 0.0)
        elif commission_type == "slab":

            if plan.slab_from_amount <= sale_amount <= plan.slab_to_amount:
                if plan.slab_commission_type == 'fixed':
                    amount = plan.slab_fixed_amount
                else:
                    amount = sale_amount * (plan.slab_percentage or 0.0) / 100.0
            else:
                amount = 0.0
        else:
            amount = sale_amount * (plan.percentage or 0.0) / 100.0

        amount = self._apply_rounding(amount, plan.rounding_method)

        if commission_type != 'slab':
            if plan.min_commission and amount < plan.min_commission:
                amount = plan.min_commission
            if plan.max_commission and amount > plan.max_commission:
                amount = plan.max_commission

        return max(amount, 0.0)

    def _apply_rounding(self, amount, rounding_method):
        if rounding_method == "round up":
            return math.ceil(amount)
        if rounding_method == "down":
            return math.floor(amount)

        return round(amount, 2)