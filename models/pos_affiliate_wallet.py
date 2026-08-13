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
from odoo import _, fields, models, api, exceptions
from odoo.exceptions import ValidationError


class PosAffiliateWallet(models.Model):
    _name = "pos.affiliate.wallet"
    _description = "POS Affiliate Wallet"

    affiliate_id = fields.Many2one(
        "pos.affiliate.partner",
        string="Affiliate",
        required=True,
        ondelete="cascade",
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    total_credit = fields.Monetary(
        string="Total Credit",
        currency_field="currency_id",
        default=0.0,
    )

    total_debit = fields.Monetary(
        string="Total Debit",
        currency_field="currency_id",
        default=0.0,
    )

    current_balance = fields.Monetary(
        string="Current Balance",
        currency_field="currency_id",
        compute="_compute_current_balance",
        store=True,
    )

    commission_count = fields.Integer(
        related="affiliate_id.commission_count",
        string="Commissions",
    )

    transaction_ids = fields.One2many(
        "pos.affiliate.wallet.transaction",
        "wallet_id",
        string="Transactions",
    )

    total_earnings = fields.Monetary(
        string="Total Earnings",
        currency_field="currency_id",
        related="affiliate_id.total_earnings",
    )

    badge_reward_amount = fields.Monetary(
        string="Badge Rewards",
        currency_field="currency_id",
        related="affiliate_id.badge_reward_amount",
    )

    badge_reward_count = fields.Integer(
        string="Badge Reward Count",
        related="affiliate_id.badge_reward_count",
    )

    birthday_reward_amount = fields.Monetary(
        string="Birthday Rewards",
        currency_field="currency_id",
        related="affiliate_id.birthday_reward_amount",
    )

    anniversary_reward_amount = fields.Monetary(
        string="Anniversary Rewards",
        currency_field="currency_id",
        related="affiliate_id.anniversary_reward_amount",
    )

    def action_view_commissions(self):
        self.ensure_one()
        return {
            'name': 'Commissions',
            'type': 'ir.actions.act_window',
            'res_model': 'pos.affiliate.commission',
            'view_mode': 'list,form',
            'domain': [('affiliate_id', '=', self.affiliate_id.id)],
            'context': {'default_affiliate_id': self.affiliate_id.id},
        }

    @api.depends("total_credit", "total_debit")
    def _compute_current_balance(self):
        for record in self:
            record.current_balance = record.total_credit - record.total_debit

    @api.constrains("affiliate_id")
    def _check_unique_affiliate(self):
        for rec in self:
            if self.search_count([
                ("affiliate_id", "=", rec.affiliate_id.id),
                ("id", "!=", rec.id),
            ]):
                raise ValidationError(
                    "A wallet already exists for this affiliate."
                )

    def _compute_display_name(self):
        for rec in self:
            rec.display_name = (
                rec.affiliate_id.name
                if rec.affiliate_id
                else _("Wallet")
            )

    @api.model
    def _get_or_create_wallet(self, affiliate):

        affiliate.ensure_one()
        wallet = self.search([("affiliate_id", "=", affiliate.id)], limit=1)
        if not wallet:
            wallet = self.create({"affiliate_id": affiliate.id})
        return wallet

    def add_credit(self, amount, commission=None, order=None, reference=None):

        self.ensure_one()

        if not amount or amount <= 0:
            return False

        previous_balance = self.current_balance
        self.total_credit += amount
        new_balance = self.current_balance

        self.env["pos.affiliate.wallet.transaction"].create({
            "wallet_id": self.id,
            "commission_id": commission.id if commission else False,
            "order_id": order.id if order else False,
            "reference": reference or (order.name if order else ""),
            "amount": amount,
            "previous_balance": previous_balance,
            "new_balance": new_balance,
            "transaction_type": "credit",
        })

        self.env['affiliate.mail.helper']._send_notification(
            config_key='wbl_pos_affiliate.notify_wallet_credit',
            template_xmlid='wbl_pos_affiliate.mail_template_wallet_credited',
            record=self,
            email_field='affiliate_id.email'
        )

        auto_generate = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.auto_generate_settlement") == "True"
        if auto_generate:
            enable_settlement = self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.enable_settlement") == "True"
            if enable_settlement:
                min_settlement = float(
                    self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.minimum_settlement", "0.0"))
                pending_settlements = self.env["pos.affiliate.settlement"].search([
                    ("affiliate_id", "=", self.affiliate_id.id),
                    ("state", "in", ["draft", "pending", "active"])
                ])
                pending_amount = sum(pending_settlements.mapped("amount"))
                available_balance = self.current_balance - pending_amount

                if available_balance > 0 and available_balance >= min_settlement:
                    try:
                        with self.env.cr.savepoint():
                            self.env["pos.affiliate.settlement"].with_context(is_auto_generate=True).create({
                                "affiliate_id": self.affiliate_id.id,
                                "wallet_id": self.id,
                                "currency_id": self.currency_id.id,
                                "amount": available_balance,
                                # "remark": "Auto-generated settlement",
                            })
                    except Exception as e:
                        pass

        if not self.env.context.get("skip_reward_processing"):
            self.affiliate_id.sudo().process_affiliate_rewards()
        return True

    def add_debit(self, amount, commission=None, order=None, reference=None):

        self.ensure_one()

        if not amount or amount <= 0:
            return False

        allow_negative = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.allow_negative_wallet",
                                                                          "False") == "True"
        min_balance = float(
            self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.minimum_wallet_balance", "0.0"))

        previous_balance = self.current_balance
        new_balance = previous_balance - amount

        if not allow_negative and new_balance < min_balance:
            raise ValidationError(
                "Insufficient wallet balance. Minimum required balance is %s." % min_balance
            )

        self.total_debit += amount
        new_balance = self.current_balance

        self.env["pos.affiliate.wallet.transaction"].create({
            "wallet_id": self.id,
            "commission_id": commission.id if commission else False,
            "order_id": order.id if order else False,
            "reference": reference or (order.name if order else ""),
            "amount": amount,
            "previous_balance": previous_balance,
            "new_balance": new_balance,
            "transaction_type": "debit",
        })
        if not self.env.context.get("skip_reward_processing"):
            self.affiliate_id.sudo().process_affiliate_rewards()
        return True


class PosAffiliateWalletTransaction(models.Model):
    _name = "pos.affiliate.wallet.transaction"
    _description = "POS Affiliate Wallet Transaction"

    wallet_id = fields.Many2one("pos.affiliate.wallet", string="Wallet", required=True, ondelete="cascade")
    affiliate_id = fields.Many2one("pos.affiliate.partner", string="Affiliate", related="wallet_id.affiliate_id",
                                   store=True)
    commission_id = fields.Many2one("pos.affiliate.commission", string="Commission")
    order_id = fields.Many2one("pos.order", string="POS Order")
    reference = fields.Char(string="Reference")

    currency_id = fields.Many2one("res.currency", related="wallet_id.currency_id", store=True)
    amount = fields.Monetary(string="Amount", currency_field="currency_id")
    previous_balance = fields.Monetary(string="Previous Balance", currency_field="currency_id")
    new_balance = fields.Monetary(string="New Balance", currency_field="currency_id")

    transaction_type = fields.Selection([
        ('credit', 'Credit'),
        ('debit', 'Debit'),
    ], string="Transaction Type", required=True)

    date = fields.Datetime(string="Date", default=fields.Datetime.now)