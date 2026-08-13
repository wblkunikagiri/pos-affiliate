from odoo import fields, models, api
class PosAffiliatePartner(models.Model):
    _name = 'pos.affiliate.partner'
    _description = 'POS Affiliate Partner'

    name = fields.Char(required=True)
    partner_id = fields.Many2one("res.partner")
    affiliate_code = fields.Char()
    commission = fields.Float()