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


class AffiliateMailHelper(models.AbstractModel):
    _name = 'affiliate.mail.helper'
    _description = 'Affiliate Mail Helper'

    @api.model
    def _send_notification(self, config_key, template_xmlid, record, email_field="email"):

        try:
            # Check if notification is enabled in settings
            is_enabled = self.env['ir.config_parameter'].sudo().get_param(config_key)
            if is_enabled != "True":
                return False

            recipient_emails = record.mapped(email_field)
            if not recipient_emails or not any(recipient_emails):
                return False
                
            # Load template
            template = self.env.ref(template_xmlid, raise_if_not_found=False)
            if not template:
                return False
                
            # Queue email
            template.send_mail(record.id, force_send=False)
            
            # Post message if record has mail.thread
            if hasattr(record, 'message_post'):
                record.message_post(body="Affiliate notification email queued.")
                
            return True
        except Exception as e:
            return False
