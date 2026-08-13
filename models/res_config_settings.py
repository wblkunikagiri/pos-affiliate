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
from odoo import models, fields, api

class ResConfigSettings(models.TransientModel):
    _inherit = 'res.config.settings'

    # General

    multiple_affiliate = fields.Boolean(
        string="Allow Multiple Affiliates",
        config_parameter="wbl_pos_affiliate.multiple_affiliate",
        help="Allow more than one affiliate on a single order.",
    )

    manual_referral_code = fields.Boolean(
        string="Generate Referral Code Manually",
        config_parameter="wbl_pos_affiliate.manual_referral_code",
        help="If enabled, you must manually input the referral code. If disabled, it auto-generates.",
    )

    affiliate_code_prefix = fields.Char(
        string="Affiliate Code Prefix",
        config_parameter="wbl_pos_affiliate.affiliate_code_prefix",
        default="AFF-",
        help="Prefix for generated codes.",
    )

    commission_plan = fields.Many2one(
        "pos.affiliate.plan",
        string="Default Commission Plan",
        config_parameter="wbl_pos_affiliate.default_commission_plan",
        help="Applied when a new affiliate is created.",
    )

    require_affiliate_approval = fields.Boolean(
        string="Require Affiliate Approval",
        config_parameter="wbl_pos_affiliate.require_affiliate_approval",
        help="Affiliates must be approved before use.",
    )

    auto_create_referral = fields.Boolean(
        string="Auto Create Referral",
        config_parameter="wbl_pos_affiliate.auto_create_referral",
        help="If enabled, referral code will be generated automatically.",
    )

    one_time_referral = fields.Boolean(
        string="One-Time Referral Code",
        config_parameter="wbl_pos_affiliate.one_time_referral",
        default=False,
        help="If enabled, a referral code can only be applied once."
    )

    # Commission

    commission_trigger = fields.Selection(
        [
            ("order_create", "POS Order Create"),
            ("order_paid", "POS Order Paid"),
            ("invoice_posted", "Invoice Posted"),
            ("invoice_paid", "Invoice Paid"),
        ],
        string="Commission Trigger",
        config_parameter="wbl_pos_affiliate.commission_trigger",
        default="order_paid",
        help="When commission should be generated automatically.",
    )

    auto_approve_commission = fields.Boolean(
        string="Auto Approve Commission",
        config_parameter="wbl_pos_affiliate.auto_approve_commission",
        help="Skip manager approval.",
    )

    commission_calculation_base = fields.Selection(
        [
            ("untaxed", "Untaxed Amount"),
            ("total", "Total Amount"),
            ("subtotal", "Subtotal"),

        ],
        string="Commission Calculation Base",
        config_parameter="wbl_pos_affiliate.commission_calculation_base",
        help="Base used for commission calculation.",
    )

    # Wallet

    wallet_credit_method = fields.Selection(
        [
            ("automatic", "Automatic"),
            ("manual", "Manual"),
        ],
        string="Wallet Credit Method",
        config_parameter="wbl_pos_affiliate.wallet_credit_method",
        default="manual",
        help="Automatic or manual wallet credit.",
    )

    allow_negative_wallet = fields.Boolean(
        string="Allow Negative Wallet",
        config_parameter="wbl_pos_affiliate.allow_negative_wallet",
        help="Allow wallet balance below zero.",
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )

    minimum_wallet_balance = fields.Float(
        string="Minimum Wallet Balance",
        config_parameter="wbl_pos_affiliate.minimum_wallet_balance",
        help="Minimum wallet balance allowed.",
    )

    auto_create_wallets = fields.Boolean(
        string="Auto Create Wallet",
        config_parameter="wbl_pos_affiliate.auto_create_wallets",
        help="Automatically create a wallet when an affiliate is created.",
    )

    # Settlement

    enable_settlement = fields.Boolean(
        string="Enable Settlement",
        config_parameter="wbl_pos_affiliate.enable_settlement",
        help="Enable payout requests.",
    )

    minimum_settlement = fields.Float(
        string="Minimum Settlement",
        config_parameter="wbl_pos_affiliate.minimum_settlement",
        help="Minimum withdrawal amount.",
    )

    settlement_frequency = fields.Selection(
        [
            ("daily", "Daily"),
            ("weekly", "Weekly"),
            ("biweekly", "Biweekly"),
            ("monthly", "Monthly"),
            ("manual", "Manual"),
        ],
        string="Settlement Frequency",
        config_parameter="wbl_pos_affiliate.settlement_frequency",
        help="Payout frequency.",
    )

    auto_generate_settlement = fields.Boolean(
        string="Auto Generate Settlement",
        config_parameter="wbl_pos_affiliate.auto_generate_settlement",
        help="Automatically generate settlements.",
    )

    require_finance_approval = fields.Boolean(
        string="Require Finance Approval",
        config_parameter="wbl_pos_affiliate.require_finance_approval",
        help="Require finance approval before settlement.",
    )

    settlement_journal = fields.Many2one(
        "account.journal",
        string="Settlement Journal",
        config_parameter="wbl_pos_affiliate.settlement_journal",
        domain=[("type", "=", "purchase")],
        default=lambda self: self.env["account.journal"].search(
            [("type", "=", "purchase")], limit=1
        ),
        help="Purchase journal used to create vendor bills for settlements.",
    )

    # Email Notifications

    notify_affiliate_on_commission = fields.Boolean(
        string="Notify Affiliate on Commission",
        config_parameter="wbl_pos_affiliate.notify_affiliate_on_commission",
    )

    notify_on_settlement = fields.Boolean(
        string="Notify on Settlement",
        config_parameter="wbl_pos_affiliate.notify_on_settlement",
    )

    notify_on_payment = fields.Boolean(
        string="Notify on Payment",
        config_parameter="wbl_pos_affiliate.notify_on_payment",
    )

    notify_wallet_credit = fields.Boolean(
        string="Notify Wallet Credit",
        config_parameter="wbl_pos_affiliate.notify_wallet_credit",
    )

    notify_on_affiliate_created = fields.Boolean(
        string="Notify on Affiliate Created",
        config_parameter="wbl_pos_affiliate.notify_on_affiliate_created",
    )

    notify_on_achievement = fields.Boolean(
        string="Notify on Achievement",
        config_parameter="wbl_pos_affiliate.notify_on_achievement",
    )

    @api.model
    def get_values(self):
        res = super(ResConfigSettings, self).get_values()

        ICP = self.env["ir.config_parameter"].sudo()
        for name, field in self._fields.items():
            icp = getattr(field, "config_parameter", None)
            if field.type != "boolean" or not icp:
                continue
            raw = ICP.get_param(icp, False)
            if isinstance(raw, str):
                res[name] = raw.strip().lower() in ("true", "1", "yes")
            else:
                res[name] = bool(raw)

        if res.get("manual_referral_code") and res.get("auto_create_referral"):
            res["auto_create_referral"] = False
        elif not res.get("manual_referral_code") and not res.get("auto_create_referral"):
            res["auto_create_referral"] = True

        return res

    @api.onchange("manual_referral_code")
    def _onchange_manual_referral_code(self):
        if self.manual_referral_code:
            self.auto_create_referral = False
        else:
            self.auto_create_referral = True

    @api.onchange("auto_create_referral")
    def _onchange_auto_create_referral(self):
        if self.auto_create_referral:
            self.manual_referral_code = False
        else:
            self.manual_referral_code = True

    def set_values(self):
        super(ResConfigSettings, self).set_values()
        seq = self.env.ref("wbl_pos_affiliate.seq_pos_affiliate_partner", raise_if_not_found=False)
        if seq:
            prefix = self.affiliate_code_prefix or "AFF-"
            seq.sudo().write({"prefix": prefix})