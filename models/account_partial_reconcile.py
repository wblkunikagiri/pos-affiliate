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
from odoo import models, api


class AccountPartialReconcile(models.Model):
    _inherit = 'account.partial.reconcile'

    @api.model_create_multi
    def create(self, vals_list):
        res = super().create(vals_list)

        trigger = self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.commission_trigger", "order_paid"
        )

        if trigger == "invoice_paid":
            commission_obj = self.env["pos.affiliate.commission"]

            for rec in res:
                moves = rec.debit_move_id.move_id | rec.credit_move_id.move_id
                for move in moves:
                    if move.move_type == "out_invoice" and move.payment_state in ("paid", "in_payment"):
                        orders = self.env["pos.order"].search([("account_move", "=", move.id)])
                        for order in orders:
                            try:
                                with self.env.cr.savepoint():
                                    commission_obj._process_affiliate_commission(order)
                            except Exception:
                                pass

        return res
