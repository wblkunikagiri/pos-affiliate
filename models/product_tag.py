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

class PosAffiliateTag(models.Model):
    _name = "pos.affiliate.tag"
    _description = "POS Affiliate Tag"

    name = fields.Char(required=True)
    color = fields.Integer()
    active = fields.Boolean(default=True)
    description = fields.Text()