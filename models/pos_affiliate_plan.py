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
from odoo import fields, models, api

class POSAffiliatePlan(models.Model):
    _name = 'pos.affiliate.plan'
    _description = 'POS Affiliate Plan'

    name = fields.Char(string='Name', required=True)

    code = fields.Char(string='Code', required=True)

    is_active = fields.Boolean(string='Is Active', default=True)

    company_id = fields.Many2one(
        'res.company',
        string='Company',
        default=lambda self: self.env.company,
        required=True,
    )

    currency_id = fields.Many2one(
        'res.currency',
        string='Currency',
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    description = fields.Text(string='Description')

    state = fields.Selection([
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('expired', 'Expired'),
        ('achieved', 'Achieved'),
    ], default='draft')

    def action_set_active(self):
        for rec in self:
            rec.state = 'active'
            rec.is_active = True

    def action_set_expired(self):
        for rec in self:
            rec.state = 'expired'

    def action_set_achieved(self):
        for rec in self:
            rec.state = 'achieved'
            rec.is_active = True

    commission_type = fields.Selection([
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed'),
        ('slab', 'Slab'),
    ])

    calculate_on = fields.Selection([
        ('sales', 'Sales'),
        ('untaxed amount', 'Untaxed Amount'),
    ])

    percentage = fields.Float(string='Percentage')

    fixed_amount = fields.Monetary(
        string="Fixed Amount",
        currency_field="currency_id"
    )

    min_commission = fields.Monetary(
        string="Min Amount",
        currency_field="currency_id"
    )

    max_commission = fields.Monetary(
        string="Max Amount",
        currency_field="currency_id"
    )

    slab_ids = fields.One2many(
        'pos.affiliate.commission.slab',
        'plan_id',
        string="Slab Lines"
    )

    slab_from_amount = fields.Float(string="From Amount")
    slab_to_amount = fields.Float(string="To Amount")
    slab_commission_type = fields.Selection([
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed Amount')
    ], string="Commission Type (Slab)")
    slab_percentage = fields.Float(string="Percentage (Slab)")
    slab_fixed_amount = fields.Monetary(
        string="Fixed Amount (Slab)",
        currency_field="currency_id"
    )

    rounding_method = fields.Selection([
        ('round up', 'Round Up'),
        ('down', 'Down'),
        ('normal', 'Normal'),
    ])

     # Validity

    start_date = fields.Date(string='Start Date')

    end_date = fields.Date(string='End Date')

    auto_expire = fields.Boolean(string='Auto Expire')

    # Customer Loyalty

    min_order_amount = fields.Monetary(
        string="Minimum Order Amount",
        currency_field="currency_id",
    )

    discount_type = fields.Selection(
        [
            ("fixed", "Fixed"),
            ("percentage", "Percentage"),
            ("free_product","Free Product")
        ],
        string="Discount Type",
    )

    discount_percentage = fields.Float(string="Discount Percentage")

    fixed_discount = fields.Float(string="Fixed Discount")

    free_product_id = fields.Many2many(
        'product.product',
        string="Free Products"
    )


    # Configuration

    approval_required = fields.Boolean(string='Approval Required')

    auto_wallet_credit = fields.Boolean(string='Auto Wallet Credit')

    note = fields.Html(string='Note')