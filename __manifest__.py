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
{
    'name': 'POS Affiliate Program',
    'version': '19.0.1.1.0',
    'description': """POS Affiliate Program, Affiliate, POS Affiliate, Affiliate Program, POS & Affiliate Management, POS Discount & Affiliate Management, POS-Sale Affiliate Management, PoS & Multi-level Affiliate, Affiliate POS, Referral Program, POS Referral, POS Commission Management, Affiliate Commission, Wallet Management, Affiliate Wallet, Settlement Management, Referral Code Management, Affiliate Rewards, Affiliate Badges, Multi Affiliate POS, Affiliate Marketing, Retail Affiliate Program, POS Referral Tracking, Customer Referral System, POS Loyalty Program, Sales Commission Automation, POS Extension, POS Referral Module, Affiliate Reward System, Affiliate Management Software, Retail Solution, Referral Commission Tracking, Commission Rules, POS Affiliate Rewards, Referral Marketing, POS Commission""",
    'summary': """POS Affiliate Program, Affiliate, POS Affiliate, Affiliate Program, POS & Affiliate Management, POS Discount & Affiliate Management, POS-Sale Affiliate Management, PoS & Multi-level Affiliate, Affiliate POS, Referral Program, POS Referral, POS Commission Management, Affiliate Commission, Wallet Management, Affiliate Wallet, Settlement Management, Referral Code Management, Affiliate Rewards, Affiliate Badges, Multi Affiliate POS, Affiliate Marketing, Retail Affiliate Program, POS Referral Tracking, Customer Referral System, POS Loyalty Program, Sales Commission Automation, POS Extension, POS Referral Module, Affiliate Reward System, Affiliate Management Software, Retail Solution, Referral Commission Tracking, Commission Rules, POS Affiliate Rewards, Referral Marketing, POS Commission""",
    'category': 'Point of sale',
    'author': 'Weblytic Labs',
    'company': 'Weblytic Labs',
    'website': 'https://store.weblyticlabs.com',
    'price': '',
    'currency': '',
    'depends': ['mail', 'point_of_sale', 'account', 'sale'],
    'assets': {
        'point_of_sale._assets_pos': [
            'wbl_pos_affiliate/static/src/js/pos_order_patch.js',
            'wbl_pos_affiliate/static/src/js/order_display_patch.js',
            'wbl_pos_affiliate/static/src/xml/order_display_patch.xml',
            'wbl_pos_affiliate/static/src/js/referral_popup.js',
            'wbl_pos_affiliate/static/src/xml/referral_popup.xml',
            'wbl_pos_affiliate/static/src/xml/create_affiliate_popup.xml',
            'wbl_pos_affiliate/static/src/xml/create_plan_popup.xml',
            'wbl_pos_affiliate/static/src/xml/referral_button.xml',
            'wbl_pos_affiliate/static/src/js/settlement_action.js',
            'wbl_pos_affiliate/static/src/js/settlement_popup.js',
            'wbl_pos_affiliate/static/src/xml/settlement_action.xml',
            'wbl_pos_affiliate/static/src/xml/settlement_popup.xml',
            'wbl_pos_affiliate/static/src/js/affiliate_wallet_popup.js',
            'wbl_pos_affiliate/static/src/js/affiliate_wallet_button.js',
            'wbl_pos_affiliate/static/src/xml/affiliate_wallet_popup.xml',
            'wbl_pos_affiliate/static/src/xml/affiliate_wallet_button.xml',
        ],
        'web.assets_backend': [
            'wbl_pos_affiliate/static/src/scss/affiliate_kanban.scss',
            'wbl_pos_affiliate/static/src/js/affiliate_dashboard.js',
            'wbl_pos_affiliate/static/src/xml/affiliate_dashboard.xml',
            'wbl_pos_affiliate/static/src/scss/affiliate_dashboard.scss',
        ],
    },
    'data': [
        'security/pos_affiliate_groups.xml',
        'security/ir.model.access.csv',

        'data/pos_affiliate_commission_sequence.xml',
        'data/wallet_settlement.xml',
        'data/mail_templates.xml',
        'data/pos_affiliate_cron.xml',

        'views/pos_affiliate.xml',
        'views/pos_affiliate_plan.xml',
        'views/pos_affiliate_rule.xml',
        'views/product_tag_views.xml',
        'views/pos_affiliate_commission.xml',
        'views/pos_affiliate_wallet.xml',
        'views/res_config_settings.xml',
        'views/affiliate_badge.xml',


        'report/affiliate_paperformats.xml',
        'report/report.xml',
        'report/affiliate_label_common.xml',
        'report/affiliate_label_2x7.xml',
        'report/affiliate_label_4x7.xml',
        'report/affiliate_label_4x12.xml',
        'report/affiliate_label_dymo.xml',
        'report/affiliate_label_zpl.xml',
        'report/affiliate_label_grid.xml',
        'report/affiliate_qr_common.xml',
        'report/affiliate_qr_2x7.xml',
        'report/affiliate_qr_4x7.xml',
        'report/affiliate_qr_4x12.xml',
        'report/affiliate_qr_dymo.xml',
        'report/affiliate_qr_zpl.xml',

        'views/pos_order_views.xml',
        'wizard/affiliate_label_wizard_views.xml',

        'views/pos_affiliate_settlement.xml',
        'views/affiliate_server_actions.xml',
        'views/pos_affiliate_menus_views.xml',
    ],
    'images': ['static/description/banner.png'],
    'live_test_url': '',
    'license': 'OPL-1',
    'installable': True,
    'auto_install': False,
    'application': True,
}