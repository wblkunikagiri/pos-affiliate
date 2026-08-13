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

class PosAffiliateRule(models.Model):
    _name = "pos.affiliate.rule"
    _description = "POS Affiliate Rule"

    name = fields.Char(string="Name")

    is_active = fields.Boolean(string="Is Active", default=True)

    sequence = fields.Integer(string="Sequence", default=10)

    plan_id = fields.Many2one(
        "pos.affiliate.plan",
        string="Plan",
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
    )

    description = fields.Text(string="Description")

    customer_ids = fields.Many2many(
        "res.partner",
        string="Customers",
    )

    customer_tag_ids = fields.Many2many(
        "res.partner.category",
        string="Customer Tags",
    )

    customer_country_ids = fields.Many2many(
        "res.country",
        string="Countries",
    )

    new_customer_only = fields.Boolean(
        string="New Customer Only",
        help="When enabled, commission is generated only for a customer's first paid order. "
             "Orders without a customer, and repeat customers, are excluded.",
    )

    affiliate_type = fields.Selection(
        [
            ("employee", "Employee"),
            ("dealer", "Dealer"),
            ("customer", "Customer"),
        ],
        string="Affiliate Type",
    )

    affiliate_level = fields.Many2one(
        "affiliate.badge",
        string="Affiliate Level",
        help="Rule applies only to affiliates who have earned this badge.",
    )

    minimum_target = fields.Monetary(
        string="Minimum Target",
        currency_field="currency_id",
    )

    minimum_wallet_balance = fields.Monetary(
        string="Minimum Wallet Balance",
        currency_field="currency_id",
    )

    experience_months = fields.Integer(
        string="Experience (Months)",
    )

    product_ids = fields.Many2many(
        "product.product",
        string="Products",
    )

    category_ids = fields.Many2many(
        "product.category",
        string="Product Categories",
    )

    attribute_ids = fields.Many2many(
        "product.attribute",
        string="Attributes",
    )

    tag_ids = fields.Many2many(
        "product.tag",
        "pos_affiliate_rule_product_tag_rel",
        "rule_id",
        "tag_id",
        string="Product Tags",
    )
