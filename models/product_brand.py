from odoo import fields, models


class PosAffiliateBrand(models.Model):
    _name = "pos.affiliate.brand"
    _description = "POS Affiliate Brand"

    name = fields.Char(required=True)
    code = fields.Char()
    active = fields.Boolean(default=True)
    description = fields.Text()