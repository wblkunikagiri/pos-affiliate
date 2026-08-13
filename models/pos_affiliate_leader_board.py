from odoo import fields, models, api

class PosAffiliateLeaderBoard(models.Model):
    _name = "pos.affiliate.leader.board"
    _description = "Affiliate Leader Board"

    name = fields.Char(string="Leader Board")