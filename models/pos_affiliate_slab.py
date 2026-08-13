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
from odoo import models, fields

class PosAffiliateCommissionSlab(models.Model):
    _name = 'pos.affiliate.commission.slab'
    _description = 'POS Affiliate Commission Slab'
    _order = 'sequence asc'

    plan_id = fields.Many2one('pos.affiliate.plan', string='Plan', required=True, ondelete='cascade')

    from_amount = fields.Float(string='From Amount', required=True)

    to_amount = fields.Float(string='To Amount', required=True)

    commission_type = fields.Selection([
        ('percentage', 'Percentage'),
        ('fixed', 'Fixed'),
    ], string='Commission Type', default='percentage', required=True)

    percentage = fields.Float(string='Percentage')

    fixed_amount = fields.Float(string='Fixed Amount')

    sequence = fields.Integer(string='Sequence', default=10)
