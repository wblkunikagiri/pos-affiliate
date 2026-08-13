from odoo import fields, models, api
class PosAffiliateType(models.Model):
    _name = "pos.affiliate.type"
    _description = "Pos Affiliate Type"

    name = fields.Char(required=True)
