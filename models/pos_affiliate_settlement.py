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
from odoo import _, fields, models, api
from odoo.exceptions import UserError, ValidationError

class PosAffiliateSettlement(models.Model):

    _name = "pos.affiliate.settlement"
    _description = "Pos Affiliate Settlement"
    _rec_name = "settlement_id"
    _order = "is_priority_affiliate desc, id desc"

    settlement_id = fields.Char(
        string="Settlement ID",
        readonly=True,
        copy=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        enable_settlement = self.env['ir.config_parameter'].sudo().get_param('wbl_pos_affiliate.enable_settlement') == 'True'
        if not enable_settlement:
            raise UserError("Settlement requests are currently disabled in the settings.")

        frequency = self.env['ir.config_parameter'].sudo().get_param('wbl_pos_affiliate.settlement_frequency', default='manual')

        for vals in vals_list:
            if vals.get("settlement_id", "New") != "New":
                continue

            affiliate = self.env["pos.affiliate.partner"].browse(vals["affiliate_id"])

            if frequency != 'manual' and not self.env.context.get('is_auto_generate'):
                last_settlement = self.search([
                    ('affiliate_id', '=', affiliate.id),
                    ('state', '!=', 'rejected')
                ], order='create_date desc', limit=1)

                if last_settlement:
                    from dateutil.relativedelta import relativedelta
                    now = fields.Datetime.now()
                    last_date = last_settlement.create_date

                    if frequency == 'daily' and now < last_date + relativedelta(days=1):
                        raise UserError(_("You can only request settlement once a day."))
                    elif frequency == 'weekly' and now < last_date + relativedelta(weeks=1):
                        raise UserError(_("You can only request settlement once a week."))
                    elif frequency == 'biweekly' and now < last_date + relativedelta(weeks=2):
                        raise UserError(_("You can only request settlement once every two weeks."))
                    elif frequency == 'monthly' and now < last_date + relativedelta(months=1):
                        raise UserError(_("You can only request settlement once a month."))

            if not vals.get("wallet_id"):
                wallet = self.env["pos.affiliate.wallet"].search([("affiliate_id", "=", affiliate.id)], limit=1)
                if wallet:
                    vals["wallet_id"] = wallet.id

            count = self.search_count([
                ("affiliate_id", "=", affiliate.id)
            ]) + 1

            vals["settlement_id"] = (
                f"SET-{str(count).zfill(5)}"
            )

        records = super().create(vals_list)
        for rec in records:
            self.env['affiliate.mail.helper']._send_notification(
                'wbl_pos_affiliate.notify_on_settlement',
                'wbl_pos_affiliate.mail_template_settlement_status',
                rec,
                email_field='affiliate_id.email'
            )
        return records

    def write(self, vals):
        res = super(PosAffiliateSettlement, self).write(vals)
        if 'state' in vals:
            for rec in self:
                self.env['affiliate.mail.helper']._send_notification(
                    'wbl_pos_affiliate.notify_on_settlement',
                    'wbl_pos_affiliate.mail_template_settlement_status',
                    rec,
                    email_field='affiliate_id.email'
                )
        return res

    @api.constrains("amount", "wallet_id", "state")
    def _check_settlement_amount(self):

        minimum_settlement = float(
            self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.minimum_settlement",
                default="0",
            )
        )

        allow_negative = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.allow_negative_wallet"
        ) == "True"

        minimum_wallet = float(
            self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.minimum_wallet_balance",
                default="0",
            )
        )

        for rec in self:
            if rec.state in ("approved", "rejected"):
                continue

            if not rec.wallet_id:
                if minimum_settlement > 0 and rec.amount < minimum_settlement:
                    raise UserError(_(
                        "Minimum settlement amount is %.2f."
                    ) % minimum_settlement)
                continue

            balance = rec.wallet_id.current_balance
            remaining = balance - rec.amount
            is_full_payout = abs(remaining - minimum_wallet) < 0.005

            if (
                minimum_settlement > 0
                and rec.amount < minimum_settlement
                and not is_full_payout
            ):
                raise UserError(_(
                    "Minimum settlement amount is %.2f, unless you are "
                    "settling the entire available balance."
                ) % minimum_settlement)

            if allow_negative:
                continue

            if rec.amount > balance or remaining < minimum_wallet:
                raise ValidationError(_(
                    "Settlement amount exceeds the available wallet balance.\n\n"
                    "Wallet Balance      : %.2f\n"
                    "Requested Amount    : %.2f\n"
                    "Minimum Wallet      : %.2f"
                ) % (
                    balance,
                    rec.amount,
                    minimum_wallet,
                ))

            if (
                minimum_settlement > 0
                and not is_full_payout
                and minimum_wallet < remaining < minimum_settlement
            ):
                raise ValidationError(_(
                    "This settlement would leave a remaining balance of %.2f, "
                    "which is below the minimum settlement amount of %.2f and "
                    "could not be withdrawn on its own later.\n\n"
                    "Settle a smaller amount that leaves at least %.2f in the "
                    "wallet, or settle the full available balance."
                ) % (
                    remaining,
                    minimum_settlement,
                    minimum_settlement,
                ))

    affiliate_id = fields.Many2one(
        'pos.affiliate.partner',
        string="Affiliate",
        required=True,
    )

    is_priority_affiliate = fields.Boolean(
        string="Priority",
        related="affiliate_id.priority_setting",
        store=True,
        help="This affiliate has earned a badge with Priority Setting enabled. "
             "Priority settlements are always sorted to the top of the list.",
    )

    priority_settle_days = fields.Integer(
        string="Settle Days",
        related="affiliate_id.settlement_days",
        store=True,
        help="Guaranteed settlement turnaround (in days) granted by the affiliate's priority badge.",
    )

    priority_account_manager_id = fields.Many2one(
        "res.users",
        string="Account Manager",
        related="affiliate_id.dedicated_account_manager",
        store=True,
        help="Dedicated account manager assigned via the affiliate's priority badge.",
    )

    wallet_id = fields.Many2one('pos.affiliate.wallet', string="Wallet")

    currency_id = fields.Many2one(
        'res.currency',
        string="Currency",
        required=True,
    )

    @api.onchange('affiliate_id')
    def _onchange_affiliate_id(self):
        for rec in self:
            if rec.affiliate_id:
                wallet = rec.affiliate_id.wallet_ids[:1]
                rec.wallet_id = wallet.id if wallet else False
                rec.currency_id = (
                        rec.affiliate_id.currency_id.id
                        or rec.env.company.currency_id.id
                )
            else:
                rec.wallet_id = False
                rec.currency_id = False

    wallet_id = fields.Many2one('pos.affiliate.wallet' , string="Wallet")

    currency_id = fields.Many2one(
        'res.currency',
        string="Currency",
        required=True,
    )

    amount = fields.Monetary(
        string="Amount",
        currency_field='currency_id',
    )

    remark = fields.Text(string="Remark")

    state = fields.Selection([
        ('draft', 'Draft'),
        ('pending', 'Pending'),
        ('active', 'Active'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected'),
    ], default='draft', required=True)

    @api.model
    def create_pos_settlement(self, vals):

        affiliate = self.env["pos.affiliate.partner"].browse(vals.get("affiliate_id"))
        if not affiliate.exists():
            raise UserError(_("Affiliate not found."))

        settlement_vals = {
            "affiliate_id": affiliate.id,
            "amount": vals.get("amount"),
            "currency_id": affiliate.currency_id.id or self.env.company.currency_id.id,
            "remark": vals.get("remark"),
        }

        settlement = self.create(settlement_vals)
        return settlement.id

    def action_set_pending(self):
        self.write({
            "state": "pending"
        })

    def action_set_active(self):
        require_finance = (
                self.env["ir.config_parameter"]
                .sudo()
                .get_param("wbl_pos_affiliate.require_finance_approval")
                == "True"
        )

        if require_finance:
            self.write({"state": "active"})
        else:
            self.action_set_approved()

    def action_set_approved(self):
        minimum_wallet = float(
            self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.minimum_wallet_balance",
                default="0",
            )
        )
        allow_negative = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.allow_negative_wallet"
        ) == "True"

        for rec in self:
            available = rec.wallet_id.current_balance
            if not rec.wallet_id:
                raise UserError(_("No wallet found for this affiliate."))

            remaining = available - rec.amount
            if not allow_negative:
                if rec.amount > available:
                    raise UserError(_(
                        "Settlement amount exceeds wallet balance."
                    ))

                if remaining < minimum_wallet:
                    raise UserError(_(
                        "Settlement cannot be approved.\n\n"
                        "Wallet Balance : %.2f\n"
                        "Settlement     : %.2f\n"
                        "Minimum Wallet : %.2f\n"
                        "Remaining      : %.2f"
                    ) % (
                                        available,
                                        rec.amount,
                                        minimum_wallet,
                                        remaining,
                                    ))

            rec.wallet_id.add_debit(
                rec.amount,
                reference=f"Settlement {rec.settlement_id}",
            )

            rec.state = "approved"

    def action_set_draft(self):
        self.write({'state': 'draft'})

    def action_set_rejected(self):
        self.write({'state': 'rejected'})

    #         Vendor Bill

    vendor_bill_id = fields.Many2one(
        "account.move",
        string="Vendor Bill",
        domain="[('move_type', '=', 'in_invoice')]",
    )

    vendor_bill_count = fields.Integer(
        string="Vendor Bills",
        compute="_compute_vendor_bill_count",
    )

    def action_create_vendor_bill(self):
        self.ensure_one()

        if self.vendor_bill_id:
            return self.action_open_vendor_bill()

        product = self.env.ref(
            "wbl_pos_affiliate.product_affiliate_settlement"
        )

        if not self.affiliate_id.partner_id:
            raise UserError("The affiliate does not have a vendor assigned.")

        journal = False

        journal_id = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.settlement_journal"
        )

        if journal_id:
            journal = self.env["account.journal"].browse(int(journal_id))

        if not journal or journal.type != "purchase":
            journal = self.env["account.journal"].search(
                [("type", "=", "purchase")],
                limit=1,
            )

        if not journal:
            raise UserError(
                "Please configure a Purchase Journal for Settlement."
            )

        move_vals = {
            "move_type": "in_invoice",
            "journal_id": journal.id,
            "partner_id": self.affiliate_id.partner_id.id,
            "invoice_date": fields.Date.context_today(self),
            "invoice_line_ids": [(0, 0, {
                "product_id": product.id,
                "name": f"Settlement - {self.affiliate_id.display_name}",
                "quantity": 1,
                "price_unit": self.amount,
                "tax_ids": False,
            })],
        }

        bill = self.env["account.move"].create(move_vals)

        self.vendor_bill_id = bill.id

        return self.action_open_vendor_bill()

    @api.depends("vendor_bill_id")
    def _compute_vendor_bill_count(self):
        for rec in self:
            rec.vendor_bill_count = 1 if rec.vendor_bill_id else 0

    def action_open_vendor_bill(self):
        self.ensure_one()

        if not self.vendor_bill_id:
            return False

        return {
            "type": "ir.actions.act_window",
            "name": "Vendor Bill",
            "res_model": "account.move",
            "view_mode": "form",
            "res_id": self.vendor_bill_id.id,
            "target": "current",
        }