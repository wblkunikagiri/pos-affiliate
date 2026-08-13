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
from odoo import models

class AffiliateQRReport(models.AbstractModel):

    _name = "report.wbl_pos_affiliate.report_affiliate_qr_2x7"
    _description = "Affiliate QR Report"

    _GRID_CONFIG = {
        "2x7": {"columns": 2, "label_height": "50mm"},
        "4x7": {"columns": 4, "label_height": "50mm"},
        "4x12": {"columns": 4, "label_height": "22mm"},
        "dymo": {"columns": 1, "label_height": "32mm"},
        "zpl": {"columns": 1, "label_height": "150mm"},
    }

    _QR_SIZE = {
        "2x7": "18mm",
        "4x7": "15mm",
        "4x12": "10mm",
        "dymo": "12mm",
        "zpl": "65mm",
    }

    def _get_report_values(self, docids, data=None):
        data = data or {}


        if not docids:
            docids = (
                self.env.context.get("active_ids")
                or (
                    [self.env.context.get("active_id")]
                    if self.env.context.get("active_id")
                    else []
                )
                or data.get("docids", [])
            )

        docs = self.env["pos.affiliate.partner"].browse(docids)

        docs._ensure_qr_code()

        label_format = data.get("label_format", "2x7")
        config = AffiliateQRReport._GRID_CONFIG.get(
            label_format,
            AffiliateQRReport._GRID_CONFIG["2x7"],
        )
        qr_size = AffiliateQRReport._QR_SIZE.get(label_format, "20mm")

        copies = max(int(data.get("copies", 1)), 1)

        return {
            "doc_ids": docids,
            "doc_model": "pos.affiliate.partner",
            "docs": docs,
            "copies": copies,
            "label_format": label_format,
            "columns": config["columns"],
            "label_height": config["label_height"],
            "qr_size": qr_size,
        }


class AffiliateQR4x7Report(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_qr_4x7"
    _description = "Affiliate QR Report (4x7)"

    def _get_report_values(self, docids, data=None):
        return AffiliateQRReport._get_report_values(self, docids, data)


class AffiliateQR4x12Report(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_qr_4x12"
    _description = "Affiliate QR Report (4x12)"

    def _get_report_values(self, docids, data=None):
        return AffiliateQRReport._get_report_values(self, docids, data)


class AffiliateQRDymoReport(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_qr_dymo"
    _description = "Affiliate QR Report (Dymo)"

    def _get_report_values(self, docids, data=None):
        return AffiliateQRReport._get_report_values(self, docids, data)


class AffiliateQRZPLReport(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_qr_zpl"
    _description = "Affiliate QR Report (ZPL)"

    def _get_report_values(self, docids, data=None):
        return AffiliateQRReport._get_report_values(self, docids, data)