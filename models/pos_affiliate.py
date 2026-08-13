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
import base64
import io
from barcode import Code128
from barcode.writer import ImageWriter
from reportlab.graphics.barcode import code128

import qrcode

from odoo import fields, models, api


class PosAffiliatePartner(models.Model):
    _name = 'pos.affiliate.partner'
    _description = 'POS Affiliate Partner'

    @api.model
    def get_affiliate_settings(self):
        return {
            "multiple_affiliate": self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.multiple_affiliate", "False") == "True",
            "require_affiliate_approval": self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.require_affiliate_approval", "False") == "True",
            "one_time_referral": self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.one_time_referral", "False") == "True",
        }

    @api.model
    def check_referral_reuse(self, affiliate_ids, partner_id):

        one_time_referral = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.one_time_referral", "False") == "True"

        if not one_time_referral or not partner_id or not affiliate_ids:
            return []

        previous_orders = self.env["pos.order"].sudo().search([
            ("partner_id", "=", partner_id),
            ("affiliate_ids", "in", affiliate_ids),
            ("state", "!=", "cancel"),
        ])

        used_affiliates = previous_orders.affiliate_ids.filtered(
            lambda affiliate: affiliate.id in affiliate_ids
        )

        return used_affiliates.mapped("name")

    def action_print_label(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Print Labels",
            "res_model": "affiliate.label.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_affiliate_id": self.id,
                "default_print_type": "label",
            },
        }

    def action_open_print_label(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Print Labels",
            "res_model": "affiliate.label.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_affiliate_id": self.id,
                "default_print_type": "label",
            },
        }

    def action_print_qr(self):
        self.ensure_one()


        return {
            "type": "ir.actions.act_window",
            "name": "Print QR",
            "res_model": "affiliate.label.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_affiliate_id": self.id,
                "default_print_type": "qr",
            },
        }

    @api.model
    def _default_state(self):
        require_approval = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.require_affiliate_approval", "True")
        return "draft" if require_approval == "True" else "approved"

    state = fields.Selection(
        [
            ('draft', 'Draft'),
            ('pending', 'Pending'),
            ('active', 'Active'),
            ('approved', 'Approved'),
        ],
        string="Status",
        default=_default_state,
        copy=False,
    )

    def action_set_pending(self):
        self.write({'state': 'pending'})

    def action_set_active(self):
        self.write({'state': 'active'})

    def action_set_approved(self):
        self.write({'state': 'approved'})

    def action_set_draft(self):
        self.write({'state': 'draft'})

    name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner",
                                 string="Customer",
                                 required=True)

    @api.onchange("partner_id")
    def _onchange_partner_id(self):
        if self.partner_id and not self.name:
            self.name = self.partner_id.name

    image = fields.Binary(
        string="Image",
        compute="_compute_image",
    )

    @api.depends("partner_id")
    def _compute_image(self):
        for rec in self:
            rec.image = rec.partner_id.image_1920

    affiliate_type = fields.Selection(
        [
            ('customer', 'Customer'),
            ('employee', 'Employee'),
            ('vendor', 'Vendor'),
        ],
        string="Affiliate Type",
        required=True
    )

    email = fields.Char(
        string="Email",
        related="partner_id.email",
        store=True,
        readonly=True,
    )

    phone = fields.Char(
        string="Phone",
        related="partner_id.phone",
        store=True,
        readonly=True,
    )

    joining_date = fields.Date(
        default=fields.Date.context_today,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
    )

    description = fields.Char()

    birthday = fields.Date(string="Birthday")

    priority_setting = fields.Boolean(
        string="Priority Setting",
        compute="_compute_badge_attributes",
    )

    settlement_days = fields.Integer(
        string="Settle Days",
        compute="_compute_badge_attributes",
    )

    dedicated_account_manager = fields.Many2one(
        'res.users',
        string="Dedicated Account Manager",
        compute="_compute_badge_attributes",
    )

    rewarded_badge_ids = fields.Many2many(
        "affiliate.badge",
        "affiliate_rewarded_badges_rel",
        string="Rewarded Badges",
    )

    last_anniversary_year = fields.Integer(default=0)
    last_birthday_year = fields.Integer(default=0)

    @api.depends("badge_ids")
    def _compute_badge_attributes(self):
        for rec in self:
            earned = rec.badge_ids
            priority_badges = earned.filtered(lambda b: b.priority_setting)
            if priority_badges:
                # Assuming the first found priority badge dictates the settings
                badge = priority_badges[0]
                rec.priority_setting = True
                rec.settlement_days = badge.settlement_days
                rec.dedicated_account_manager = badge.dedicated_account_manager
            else:
                rec.priority_setting = False
                rec.settlement_days = 0
                rec.dedicated_account_manager = False

    is_manual_referral_code = fields.Boolean(
        compute="_compute_is_manual_referral_code"
    )

    def _compute_is_manual_referral_code(self):
        manual_code = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.manual_referral_code",
                                                                       "False") == "True"
        auto_create = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.auto_create_referral",
                                                                       str(not manual_code)) == "True"
        for rec in self:
            rec.is_manual_referral_code = not auto_create

    referral_code = fields.Char(
        string="Referral Code",
        copy=False,
    )

    qr_code = fields.Binary(
        string="QR Code",
        readonly=True,
    )

    def _generate_qr_image(self):

        self.ensure_one()

        qr = qrcode.QRCode(
            version=1,
            box_size=8,
            border=2,
        )
        qr_data = []
        qr_data.append(f"Affiliate Name: {self.name or 'N/A'}")
        qr_data.append(f"Referral Code: {self.referral_code or 'N/A'}")
        if self.email:
            qr_data.append(f"Email: {self.email}")
        if self.phone:
            qr_data.append(f"Phone: {self.phone}")
        if self.plan_id:
            qr_data.append(f"Plan: {self.plan_id.name}")

        qr_text = "\n".join(qr_data)
        qr.add_data(qr_text)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")

        buffer = io.BytesIO()
        img.save(buffer, format="PNG")

        data = base64.b64encode(buffer.getvalue())
        buffer.close()

        return data

    def action_generate_qr(self):
        self.ensure_one()
        manual_code = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.manual_referral_code",
                                                                       "False") == "True"
        auto_create = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.auto_create_referral",
                                                                       str(not manual_code)) == "True"

        if not self.referral_code:
            if not auto_create:
                from odoo.exceptions import UserError
                raise UserError(
                    "Manual Referral Code Generation is enabled. Please enter a Referral Code in the Affiliate Settings before generating the QR.")
            else:
                code = self.env["ir.sequence"].next_by_code("pos.affiliate.partner")
                if code:
                    self.referral_code = code

        if self.referral_code:
            self.qr_code = self._generate_qr_image()

    def _ensure_qr_code(self):
        manual_code = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.manual_referral_code",
                                                                       "False") == "True"
        auto_create = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.auto_create_referral",
                                                                       str(not manual_code)) == "True"
        for rec in self:
            if not rec.referral_code and auto_create:
                code = self.env["ir.sequence"].next_by_code("pos.affiliate.partner")
                if code:
                    rec.referral_code = code

            if not rec.qr_code and rec.referral_code:
                rec.qr_code = rec._generate_qr_image()

    barcode_image = fields.Binary(
        string="Barcode",
        compute="_compute_barcode",
    )

    @api.depends("referral_code")
    def _compute_barcode(self):
        for rec in self:
            rec.barcode_image = False

            if not rec.referral_code:
                continue

            buffer = io.BytesIO()

            Code128(
                rec.referral_code,
                writer=ImageWriter(),
            ).write(
                buffer,
                {
                    "module_width": 0.2,
                    "module_height": 15,
                    "font_size": 10,
                    "text_distance": 5,
                    "quiet_zone": 2,
                    "write_text": False,
                },
            )

            rec.barcode_image = base64.b64encode(buffer.getvalue())

            buffer.close()

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id.id,
    )

    wallet_ids = fields.One2many(
        "pos.affiliate.wallet",
        "affiliate_id",
        string="Wallets",
    )

    wallet_balance = fields.Monetary(
        string="Wallet Balance",
        currency_field="currency_id",
        compute="_compute_wallet_balance",
        store=True,
    )

    @api.depends("wallet_ids.current_balance")
    def _compute_wallet_balance(self):
        for rec in self:
            wallet = rec.wallet_ids[:1]
            rec.wallet_balance = wallet.current_balance if wallet else 0.0

    total_earnings = fields.Monetary(
        string="Total Earnings",
        currency_field="currency_id",
        compute="_compute_reward_kpis",
    )

    badge_reward_amount = fields.Monetary(
        string="Badge Rewards",
        currency_field="currency_id",
        compute="_compute_reward_kpis",
    )

    badge_reward_count = fields.Integer(
        string="Badge Reward Count",
        compute="_compute_reward_kpis",
    )

    birthday_reward_amount = fields.Monetary(
        string="Birthday Rewards",
        currency_field="currency_id",
        compute="_compute_reward_kpis",
    )

    anniversary_reward_amount = fields.Monetary(
        string="Anniversary Rewards",
        currency_field="currency_id",
        compute="_compute_reward_kpis",
    )

    @api.depends(
        "wallet_ids.total_credit",
        "wallet_ids.transaction_ids.amount",
        "wallet_ids.transaction_ids.reference",
        "wallet_ids.transaction_ids.transaction_type",
    )
    def _compute_reward_kpis(self):
        Transaction = self.env["pos.affiliate.wallet.transaction"]
        for rec in self:
            rec.total_earnings = sum(rec.wallet_ids.mapped("total_credit"))

            credit_txns = rec.wallet_ids.transaction_ids.filtered(
                lambda t: t.transaction_type == "credit"
            )

            badge_txns = credit_txns.filtered(
                lambda t: t.reference and t.reference.startswith("Bonus Reward for Badge")
            )
            rec.badge_reward_amount = sum(badge_txns.mapped("amount"))
            rec.badge_reward_count = len(badge_txns)

            birthday_txns = credit_txns.filtered(
                lambda t: t.reference == "Birthday Reward"
            )
            rec.birthday_reward_amount = sum(birthday_txns.mapped("amount"))

            anniversary_txns = credit_txns.filtered(
                lambda t: t.reference and t.reference.startswith("Anniversary Reward")
            )
            rec.anniversary_reward_amount = sum(anniversary_txns.mapped("amount"))

    settlement_count = fields.Integer(
        string="Settlements",
        compute="_compute_settlement_count",
    )

    commission_count = fields.Integer(
        string="Commissions",
        compute="_compute_commission_count",
    )

    def _compute_settlement_count(self):
        for rec in self:
            rec.settlement_count = self.env['pos.affiliate.settlement'].search_count([('affiliate_id', '=', rec.id)])

    def _compute_commission_count(self):
        for rec in self:
            rec.commission_count = self.env['pos.affiliate.commission'].search_count([('affiliate_id', '=', rec.id)])

    def action_view_wallet(self):
        self.ensure_one()
        return {
            'name': 'Wallet',
            'type': 'ir.actions.act_window',
            'res_model': 'pos.affiliate.wallet',
            'view_mode': 'list,form',
            'domain': [('affiliate_id', '=', self.id)],
            'context': {'default_affiliate_id': self.id},
        }

    def action_view_settlements(self):
        self.ensure_one()
        return {
            'name': 'Settlements',
            'type': 'ir.actions.act_window',
            'res_model': 'pos.affiliate.settlement',
            'view_mode': 'list,form',
            'domain': [('affiliate_id', '=', self.id)],
            'context': {'default_affiliate_id': self.id},
        }

    def action_view_commissions(self):
        self.ensure_one()
        return {
            'name': 'Commissions',
            'type': 'ir.actions.act_window',
            'res_model': 'pos.affiliate.commission',
            'view_mode': 'list,form',
            'domain': [('affiliate_id', '=', self.id)],
            'context': {'default_affiliate_id': self.id},
        }

    @api.model
    def _default_plan_id(self):
        plan_id = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.default_commission_plan")
        if plan_id:
            return int(plan_id)
        return False

    plan_id = fields.Many2one(
        'pos.affiliate.plan',
        string="Plan",
        required=True,
        default=_default_plan_id,
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        manual_code = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.manual_referral_code",
                                                                       "False") == "True"
        auto_create = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.auto_create_referral",
                                                                       str(not manual_code)) == "True"
        auto_create_wallets = self.env["ir.config_parameter"].sudo().get_param("wbl_pos_affiliate.auto_create_wallets",
                                                                               "True") == "True"

        for rec in records:
            if not rec.referral_code and auto_create:
                code = self.env["ir.sequence"].next_by_code("pos.affiliate.partner")
                if code:
                    rec.referral_code = code

            if auto_create_wallets and not rec.wallet_ids:
                self.env["pos.affiliate.wallet"].create({
                    "affiliate_id": rec.id,
                })

        for rec in records:
            self.env['affiliate.mail.helper']._send_notification(
                config_key='wbl_pos_affiliate.notify_on_affiliate_created',
                template_xmlid='wbl_pos_affiliate.mail_template_affiliate_created',
                record=rec,
                email_field='email'
            )

        records.process_affiliate_rewards()
        return records

    def action_open_label_wizard(self):
        self.ensure_one()

        return {
            "type": "ir.actions.act_window",
            "name": "Print Label",
            "res_model": "affiliate.label.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_affiliate_id": self.id,
                "default_print_type": "label",
            },
        }

    def action_open_qr_wizard(self):
        self.ensure_one()


        return {
            "type": "ir.actions.act_window",
            "name": "Print QR",
            "res_model": "affiliate.label.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_affiliate_id": self.id,
                "default_print_type": "qr",
            },
        }

    badge_ids = fields.Many2many(
        "affiliate.badge",
        string="Badges",
        compute="_compute_badge_ids",
    )

    def _compute_badge_ids(self):
        badge_model = self.env["affiliate.badge"]
        badges = badge_model.search([('is_published', '=', True)])
        for rec in self:
            earned = badge_model.browse()
            for badge in badges:
                val = badge._get_affiliate_value(rec, badge.type)
                if badge._compare(val, badge.operator, badge.value):
                    earned |= badge
            rec.badge_ids = earned

    @api.model
    def _cron_process_affiliate_rewards(self):
        affiliates = self.search([('state', 'in', ['active', 'approved'])])
        affiliates.process_affiliate_rewards()

    def process_affiliate_rewards(self):
        self.env.flush_all()
        today = fields.Date.context_today(self)

        for affiliate in self:
            earned_badges = affiliate.badge_ids

            # 1. Bonus Reward for New Badges
            new_badges = earned_badges - affiliate.rewarded_badge_ids
            for badge in new_badges:
                affiliate.rewarded_badge_ids = [(4, badge.id)]
                if badge.bonus_amount > 0:
                    wallet = self.env['pos.affiliate.wallet']._get_or_create_wallet(affiliate)
                    wallet.with_context(skip_reward_processing=True).add_credit(
                        badge.bonus_amount, reference=f"Bonus Reward for Badge: {badge.name}"
                    )

                # Notify on Achievement
                notify_on = self.env["ir.config_parameter"].sudo().get_param(
                    "wbl_pos_affiliate.notify_on_achievement") == "True"
                if notify_on:
                    self.env['affiliate.mail.helper'].with_context(badge_name=badge.name)._send_notification(
                        config_key='wbl_pos_affiliate.notify_on_achievement',
                        template_xmlid='wbl_pos_affiliate.mail_template_badge_achieved',
                        record=affiliate,
                        email_field='email'
                    )

            # 2. Anniversary Reward
            if affiliate.joining_date:
                years_diff = today.year - affiliate.joining_date.year
                is_anniversary = (
                            today.month == affiliate.joining_date.month and today.day == affiliate.joining_date.day and years_diff > 0)
                if is_anniversary and affiliate.last_anniversary_year != today.year:
                    max_anni_reward = max(earned_badges.mapped('anniversary_reward'),
                                          default=0.0) if earned_badges else 0.0
                    if max_anni_reward > 0:
                        wallet = self.env['pos.affiliate.wallet']._get_or_create_wallet(affiliate)
                        wallet.with_context(skip_reward_processing=True).add_credit(
                            max_anni_reward, reference=f"Anniversary Reward ({years_diff} Year)"
                        )
                    affiliate.last_anniversary_year = today.year

            # 3. Birthday Reward
            if affiliate.birthday:
                is_birthday = (today.month == affiliate.birthday.month and today.day == affiliate.birthday.day)
                if is_birthday and affiliate.last_birthday_year != today.year:
                    max_bday_reward = max(earned_badges.mapped('birthday_reward'),
                                          default=0.0) if earned_badges else 0.0
                    if max_bday_reward > 0:
                        wallet = self.env['pos.affiliate.wallet']._get_or_create_wallet(affiliate)
                        wallet.with_context(skip_reward_processing=True).add_credit(
                            max_bday_reward, reference="Birthday Reward"
                        )
                    affiliate.last_birthday_year = today.year

    def action_process_rewards_now(self):

        self.process_affiliate_rewards()
        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": "Rewards Processed",
                "message": "Badge, birthday and anniversary rewards have been re-evaluated.",
                "type": "success",
                "sticky": False,
            },
        }

    def write(self, vals):
        result = super().write(vals)
        if {'birthday', 'joining_date', 'state'} & set(vals.keys()):
            self.process_affiliate_rewards()
        return result

    top_badge_name = fields.Char(
        string="Top Badge",
        compute="_compute_top_badge_name",
    )

    achievements_html = fields.Html(
        string="Achievements HTML",
        compute="_compute_achievements_html",
        sanitize=False,
    )

    def _compute_achievements_html(self):
        badge_model = self.env["affiliate.badge"]
        all_badges = badge_model.search([('is_published', '=', True)], order='id asc')

        for rec in self:
            earned_ids = rec.badge_ids.ids
            unlocked_count = len(earned_ids)
            total_count = len(all_badges)

            html = f"""
            <div class="wbl-achievements-section" style="position: relative;">
                <div class="wbl-header-wrapper d-flex justify-content-between align-items-center mb-4">
                    <h3 class="wbl-card-title mb-0" style="font-size: 1.1rem; color: #111827; font-weight: 600; display: flex; align-items: center; gap: 8px;"><i class="fa fa-trophy" style="color: #9CA3AF;"></i> Achievements ({unlocked_count} / {total_count} Unlocked)</h3>
                </div>

                <div class="wbl-badges-wrapper">
                    <div class="d-flex flex-wrap" style="gap: 16px;">
            """

            earned_html = ""
            unearned_html = ""

            for badge in all_badges:
                is_earned = badge.id in earned_ids
                if is_earned:
                    img_url = f"/web/image/affiliate.badge/{badge.id}/image"
                    earned_html += f"""
                    <div class="d-flex flex-column align-items-center justify-content-center text-center p-3" style="border: 1px solid #F3F4F6; border-radius: 16px; background: white; box-shadow: 0 4px 12px rgba(0,0,0,0.03); width: 140px;">
                        <img src="{img_url}" style="width: 56px; height: 56px; object-fit: contain; margin-bottom: 12px; filter: drop-shadow(0 4px 6px rgba(0,0,0,0.1));" alt="{badge.name}"/>
                        <strong style="font-size: 14px; color: #111827; margin-bottom: 8px;">{badge.name}</strong>
                        <span class="badge rounded-pill" style="font-size: 0.7rem; padding: 4px 12px; font-weight: 600; background: #D1FAE5; color: #059669; border: 1px solid #A7F3D0;">Earned</span>
                    </div>
                    """
                else:
                    target_text = f"Unlock at {badge.value}"
                    if badge.type == 'total_sale':
                        target_text = f"Unlock at ${badge.value:,.0f} Sales"
                    elif badge.type == 'commission_earned':
                        target_text = f"Unlock at ${badge.value:,.0f} Commission"
                    elif badge.type == 'referral_count':
                        target_text = f"Unlock at {int(badge.value)} Referrals"
                    elif badge.type == 'order_count':
                        target_text = f"Unlock at {int(badge.value)} Orders"

                    unearned_html += f"""
                    <div class="d-flex flex-column align-items-center justify-content-center text-center p-3" style="border: 1px dashed #E5E7EB; border-radius: 16px; background: #F9FAFB; width: 140px; opacity: 0.8;">
                        <div style="width: 56px; height: 56px; background: #E5E7EB; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-bottom: 12px;">
                            <i class="fa fa-lock" style="font-size: 20px; color: #9CA3AF;"></i>
                        </div>
                        <strong style="font-size: 14px; color: #4B5563; margin-bottom: 4px;">{badge.name}</strong>
                        <span style="font-size: 0.7rem; color: #6B7280; text-align: center; line-height: 1.2;">{target_text}</span>
                    </div>
                    """

            html += earned_html
            html += f"""
                        <details class="wbl-badges-details" style="display: contents;">
                            <summary class="text-primary mb-0" style="list-style: none; cursor: pointer; position: absolute; top: 0; right: 0; font-size: 0.9rem; font-weight: 500;">
                                <span class="wbl-view-all">View All Badges <i class="fa fa-arrow-down"></i></span>
                                <span class="wbl-hide-all" style="display: none;">Hide All Badges <i class="fa fa-arrow-up"></i></span>
                            </summary>
            """
            html += unearned_html
            html += """
                        </details>
                    </div>
                </div>
            </div>
            """

            rec.achievements_html = html

    @api.depends("badge_ids")
    def _compute_top_badge_name(self):
        for rec in self:
            if rec.badge_ids:
                rec.top_badge_name = rec.badge_ids[0].name.lower() if rec.badge_ids[0].name else ""
            else:
                rec.top_badge_name = ""