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
from odoo import models, fields, api


class PosOrder(models.Model):
    _inherit = 'pos.order'

    affiliate_id = fields.Many2one(
        "pos.affiliate.partner",
        string="Referral Affiliate (Legacy)",
    )
    affiliate_ids = fields.Many2many(
        "pos.affiliate.partner",
        string="Referral Affiliates",
    )

    @api.model_create_multi
    def create(self, vals_list):
        return super().create(vals_list)

    def action_generate_commission(self):
        self.ensure_one()
        self.env["pos.affiliate.commission"]._process_affiliate_commission(self)
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': 'Success',
                'message': 'Commission processing triggered successfully.',
                'sticky': False,
            }
        }

    @api.model
    def _order_fields(self, ui_order):
        vals = super()._order_fields(ui_order)
        vals.pop("affiliate_id", None)
        vals.pop("affiliate_ids", None)

        affiliate_ids_payload = ui_order.get("affiliate_ids")
        if affiliate_ids_payload:
            ids = [a["id"] if isinstance(a, dict) else int(a) for a in affiliate_ids_payload if a]
            vals["affiliate_ids"] = [(6, 0, ids)]
        else:
            affiliate = ui_order.get("affiliate_id") or ui_order.get("referral_affiliate")
            if affiliate:
                if isinstance(affiliate, dict):
                    vals["affiliate_ids"] = [(6, 0, [affiliate.get("id")])]
                elif isinstance(affiliate, (int, float)):
                    vals["affiliate_ids"] = [(6, 0, [int(affiliate)])]
                elif isinstance(affiliate, (list, tuple)) and affiliate:
                    vals["affiliate_ids"] = [(6, 0, [affiliate[0]])]

        return vals

    def _get_commission_trigger(self):
        return self.env["ir.config_parameter"].sudo().get_param(
            "wbl_pos_affiliate.commission_trigger",
            "order_paid",
        )

    @api.model
    def sync_from_ui(self, orders):
        res = super().sync_from_ui(orders)

        uuids = [order.get("uuid") for order in orders if order.get("uuid")]
        if not uuids:
            return res

        processed_orders = self.search([("uuid", "in", uuids)])
        if not processed_orders:
            return res

        processed_orders.invalidate_recordset()

        trigger = self._get_commission_trigger()

        commission_obj = self.env["pos.affiliate.commission"]

        for order in processed_orders:

            should_process = False

            if trigger == "order_create":
                should_process = True
            elif trigger == "order_paid" and order.state in ("paid", "done", "invoiced"):
                should_process = True
            elif trigger == "invoice_posted" and order.account_move and order.account_move.state == "posted":
                should_process = True
            elif trigger == "invoice_paid" and order.account_move and order.account_move.payment_state in ("paid", "in_payment"):
                should_process = True


            if not should_process:
                continue

            if not order.affiliate_ids:
                continue


            try:
                with self.env.cr.savepoint():
                    commission_obj._process_affiliate_commission(order)
            except Exception:
                pass

        return res

    def _generate_pos_order_invoice(self):
        res = super()._generate_pos_order_invoice()

        trigger = self._get_commission_trigger()

        if trigger not in ("invoice_posted", "invoice_paid"):
            return res

        commission_obj = self.env["pos.affiliate.commission"]

        for order in self:
            if order.account_move:
                if trigger == "invoice_paid" and order.account_move.payment_state not in ("paid", "in_payment"):
                    continue
                try:
                    with self.env.cr.savepoint():
                        commission_obj._process_affiliate_commission(order)
                except Exception:
                    pass

        return res