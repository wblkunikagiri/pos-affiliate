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

class AffiliateLabelReport(models.AbstractModel):

    _name = "report.wbl_pos_affiliate.report_affiliate_label"
    _description = "Affiliate Label Report"

    _GRID_CONFIG = {
        "2x7": {
    "columns": 2,
    "label_height": "38mm",
    "barcode_height": "16mm",
},
"4x7": {
    "columns": 4,
    "label_height": "38mm",
    "barcode_height": "10mm",
},
"4x12": {
    "columns": 4,
    "label_height": "22mm",
    "barcode_height": "7mm",
},
"dymo": {
    "columns": 1,
    "label_height": "32mm",
    "barcode_height": "12mm",
},
"zpl": {
    "columns": 1,
    "label_height": "150mm",
    "barcode_height": "40mm",
},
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


        label_format = data.get("label_format", "2x7")
        config = AffiliateLabelReport._GRID_CONFIG.get(
            label_format,
            AffiliateLabelReport._GRID_CONFIG["2x7"],
        )
        barcode_height = {
            "2x7": "12mm",
            "4x7": "9mm",
            "4x12": "6mm",
            "dymo": "10mm",
            "zpl": "18mm",
        }.get(label_format, "12mm")

        copies = max(data.get("copies", 1), 1)

        return {
            "doc_ids": docids,
            "doc_model": "pos.affiliate.partner",
            "docs": docs,
            "copies": copies,
            "extra_content": data.get("extra_content", "nothing"),
            "label_format": label_format,
            "columns": config["columns"],
            "label_height": config["label_height"],
            "barcode_height": barcode_height,
        }


class AffiliateLabelDymoReport(models.AbstractModel):

    _name = "report.wbl_pos_affiliate.report_affiliate_label_dymo"
    _description = "Affiliate Label Report (Dymo)"

    def _get_report_values(self, docids, data=None):
        return AffiliateLabelReport._get_report_values(self, docids, data)


class AffiliateLabel2x7Report(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_label_2x7"
    _description = "Affiliate Label Report (2x7)"

    def _get_report_values(self, docids, data=None):
        return AffiliateLabelReport._get_report_values(self, docids, data)


class AffiliateLabel4x7Report(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_label_4x7"
    _description = "Affiliate Label Report (4x7)"

    def _get_report_values(self, docids, data=None):
        return AffiliateLabelReport._get_report_values(self, docids, data)


class AffiliateLabel4x12Report(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_label_4x12"
    _description = "Affiliate Label Report (4x12)"

    def _get_report_values(self, docids, data=None):
        return AffiliateLabelReport._get_report_values(self, docids, data)


class AffiliateLabelZPLReport(models.AbstractModel):
    _name = "report.wbl_pos_affiliate.report_affiliate_label_zpl"
    _description = "Affiliate Label Report (ZPL)"

    def _get_report_values(self, docids, data=None):
        return AffiliateLabelReport._get_report_values(self, docids, data)


