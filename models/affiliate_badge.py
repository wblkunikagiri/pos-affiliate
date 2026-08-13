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
from odoo import fields, models

class AffiliateBadge(models.Model):

    _name = "affiliate.badge"
    _description = "Affiliate Badge"

    name = fields.Char(string="Name")

    image = fields.Image(string="Image")

    code = fields.Char(string="Code" , required=True)


    is_published = fields.Boolean(string="Is published")

    def action_toggle_is_published(self):
        for rec in self:
            rec.is_published = not rec.is_published

    description = fields.Html(string="Description")

    condition = fields.Text(string="Condition")

    type = fields.Selection([
        ('total_sale','Total sale'),
        ('commission_earned', 'Commission Earned'),
        ('referral_count', 'Referral Count'),
        ('order_count', 'Number of orders'),
        ('wallet_balance', 'Wallet Balance'),
    ], default='total_sale' , string="Type")

    operator = fields.Selection([
        ('>', '>'),
        ('<', '<'),
        ('>=', '>='),
        ('<=', '<='),
        ('==', '=='),
    ], default='>', string="Operator")

    value = fields.Float(string="Value" , required=True)

    def check_affiliate_badges(self, affiliate):

        badges = self.search([('is_published', '=', True)])

        commands = [(5, 0, 0)]

        for badge in badges:

            value = badge._get_affiliate_value(
                affiliate,
                badge.type
            )

            if badge._compare(
                    value,
                    badge.operator,
                    badge.value
            ):
                commands.append((4, badge.id))

        affiliate.badge_ids = commands

    def _get_affiliate_value(self, affiliate, badge_type):

        commissions = self.env['pos.affiliate.commission'].search([('affiliate_id', '=', affiliate.id)])

        if badge_type == "total_sale":
            return sum(commissions.mapped('sale_amount'))

        elif badge_type == "commission_earned":
            return sum(commissions.mapped('commission_amount'))

        elif badge_type == "referral_count":
            return len(commissions.mapped('customer_id'))

        elif badge_type == "order_count":
            return len(commissions)

        elif badge_type == "wallet_balance":
            return affiliate.wallet_balance

        return 0

    def _compare(self, left, operator, right):

        if operator == ">":
            return left > right

        if operator == "<":
            return left < right

        if operator == ">=":
            return left >= right

        if operator == "<=":
            return left <= right

        if operator == "==":
            return left == right

        return False

    currency_id = fields.Many2one(
        "res.currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    bonus_amount = fields.Monetary(
        currency_field="currency_id"
    )

    birthday_reward = fields.Monetary(
        currency_field="currency_id"
    )

    anniversary_reward = fields.Monetary(
        currency_field="currency_id"
    )

    priority_setting = fields.Boolean(string="Priority Setting")

    settlement_days = fields.Integer(string="Settle Days")

    dedicated_account_manager = fields.Many2one('res.users')
