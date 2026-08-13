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
from odoo.exceptions import UserError

class AffiliateLabelWizard(models.TransientModel):
    _name = "affiliate.label.wizard"
    _description = "Affiliate Label Wizard"

    affiliate_id = fields.Many2one(
        "pos.affiliate.partner",
        readonly=True,
    )

    copies = fields.Integer(
        default=1,
        required=True,
    )
    print_type = fields.Selection(
        [
            ("label", "Label"),
            ("qr", "QR"),
        ],
        default="label",
    )

    label_format = fields.Selection(
        [
            ("dymo", "Dymo"),
            ("2x7", "2 x 7"),
            ("4x7", "4 x 7"),
            ("4x12", "4 x 12"),
            ("zpl", "ZPL Labels"),
        ],
        string="Format",
        default="2x7",
        required=True,
    )


    extra_content = fields.Selection(
        [
            ("nothing", ""),
            ("ref", "Internal Reference"),
            ("barcode", "Barcode"),
        ],
        string="Extra Content",
    )

    def action_print(self):
        self.ensure_one()

        affiliate = self.affiliate_id

        if not affiliate:
            affiliate = self.env["pos.affiliate.partner"].browse(
                self.env.context.get("default_affiliate_id")
            )

        if not affiliate:
            raise UserError("Affiliate not found.")

        if not affiliate.referral_code:
            affiliate.referral_code = self.env["ir.sequence"].next_by_code(
                "pos.affiliate.partner"
            )

        if self.print_type == "qr":

            affiliate._ensure_qr_code()

            if self.label_format == "dymo":
                xml_id = "wbl_pos_affiliate.action_report_affiliate_qr_dymo"
            elif self.label_format == "2x7":
                xml_id = "wbl_pos_affiliate.action_report_affiliate_qr_2x7"
            elif self.label_format == "4x7":
                xml_id = "wbl_pos_affiliate.action_report_affiliate_qr_4x7"
            elif self.label_format == "4x12":
                xml_id = "wbl_pos_affiliate.action_report_affiliate_qr_4x12"
            else:
                xml_id = "wbl_pos_affiliate.action_report_affiliate_qr_zpl"

            return self.env.ref(xml_id).report_action(
                affiliate,
                data={
                    "label_format": self.label_format,
                    "copies": self.copies,
                },
            )

        if self.label_format == "dymo":
            xml_id = "wbl_pos_affiliate.action_report_affiliate_label_dymo"
        elif self.label_format == "2x7":
            xml_id = "wbl_pos_affiliate.action_report_affiliate_label_2x7"
        elif self.label_format == "4x7":
            xml_id = "wbl_pos_affiliate.action_report_affiliate_label_4x7"
        elif self.label_format == "4x12":
            xml_id = "wbl_pos_affiliate.action_report_affiliate_label_4x12"
        else:
            xml_id = "wbl_pos_affiliate.action_report_affiliate_label_zpl"

        return self.env.ref(xml_id).report_action(
            affiliate,
            data={
                "label_format": self.label_format,
                "copies": self.copies,
                "extra_content": self.extra_content,
            },
        )