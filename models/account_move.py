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


class AccountMove(models.Model):
    _inherit = 'account.move'

    def write(self, vals):
        res = super().write(vals)

        if "payment_state" in vals:

            trigger = self.env["ir.config_parameter"].sudo().get_param(
                "wbl_pos_affiliate.commission_trigger",
                "order_paid",
            )

            if trigger == "invoice_paid":

                commission_obj = self.env["pos.affiliate.commission"]

                for move in self:
                    if (
                            move.move_type == "out_invoice"
                            and move.payment_state in ("paid", "in_payment")
                    ):

                        orders = self.env["pos.order"].search([
                            ("account_move", "=", move.id)
                        ])

                        for order in orders:

                            try:
                                with self.env.cr.savepoint():
                                    commission_obj._process_affiliate_commission(order)
                            except Exception:
                                pass

        # Settlement email
        for move in self:
            if (
                    "payment_state" in vals
                    and move.payment_state in ("paid", "in_payment")
                    and move.move_type == "in_invoice"
            ):
                self.env["affiliate.mail.helper"]._send_notification(
                    config_key="wbl_pos_affiliate.notify_on_settlement",
                    template_xmlid="wbl_pos_affiliate.mail_template_settlement_completed",
                    record=move,
                    email_field="partner_id.email",
                )

        return res


class AccountPayment(models.Model):
    _inherit = 'account.payment'

    def action_post(self):
        res = super().action_post()
        for payment in self:
            self.env['affiliate.mail.helper']._send_notification(
                config_key='wbl_pos_affiliate.notify_on_payment',
                template_xmlid='wbl_pos_affiliate.mail_template_payment_completed',
                record=payment,
                email_field='partner_id.email'
            )
        return res
