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
from datetime import datetime, timedelta


class PosAffiliateDashboard(models.AbstractModel):
    _name = "pos.affiliate.dashboard"
    _description = "POS Affiliate Dashboard"

    @api.model
    def get_dashboard_data(self, filter_date='last_30_days', search_term='', offset=0, limit=10):

        domain = []
        today = fields.Date.context_today(self)

        if filter_date == 'today':
            domain = [('create_date', '>=', today)]
        elif filter_date == 'yesterday':
            domain = [('create_date', '>=', today - timedelta(days=1)), ('create_date', '<', today)]
        elif filter_date == 'last_7_days':
            domain = [('create_date', '>=', today - timedelta(days=7))]
        elif filter_date == 'last_30_days':
            domain = [('create_date', '>=', today - timedelta(days=30))]
        elif filter_date == 'last_90_days':
            domain = [('create_date', '>=', today - timedelta(days=90))]
        elif filter_date == 'this_month':
            domain = [('create_date', '>=', today.replace(day=1))]
        elif filter_date == 'last_month':
            start = (today.replace(day=1) - timedelta(days=1)).replace(day=1)
            domain = [('create_date', '>=', start), ('create_date', '<', today.replace(day=1))]
        elif filter_date == 'this_year':
            domain = [('create_date', '>=', today.replace(month=1, day=1))]

        affiliate_domain = list(domain)
        commission_domain = list(domain)
        if search_term:
            affiliate_domain += [('name', 'ilike', search_term)]
            commission_domain += ['|', ('affiliate_id.name', 'ilike', search_term),
                                  ('customer_id.name', 'ilike', search_term)]

        affiliate_env = self.env['pos.affiliate.partner']
        commission_env = self.env['pos.affiliate.commission']
        wallet_env = self.env['pos.affiliate.wallet'] if 'pos.affiliate.wallet' in self.env else None
        currency = self.env.company.currency_id

        # KPIs
        affiliates = affiliate_env.search(affiliate_domain)
        commissions = commission_env.search(commission_domain)

        total_sales = sum(commissions.mapped('sale_amount'))
        total_comm = sum(commissions.mapped('commission_amount'))
        paid_comm = sum(commissions.filtered(lambda c: c.state == 'active').mapped('commission_amount'))
        pending_comm = sum(commissions.filtered(lambda c: c.state == 'draft').mapped('commission_amount'))
        wallet_balance = sum(affiliates.mapped('wallet_balance')) if affiliates else 0

        # Dynamic Charts
        # 1. Monthly Sales & Commission (Line/Bar)
        months = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        monthly_sales = {m: 0 for m in months}
        monthly_comm = {m: 0 for m in months}
        for c in commission_env.search([]):
            if c.create_date:
                m = c.create_date.strftime('%b')
                monthly_sales[m] += c.sale_amount
                monthly_comm[m] += c.commission_amount

        sales_data = [monthly_sales[m] for m in months]
        comm_data = [monthly_comm[m] for m in months]
        sales_active = sum(1 for v in sales_data if v > 0)

        # 2. Affiliate Growth (Area)
        monthly_growth = {m: 0 for m in months}
        for a in affiliate_env.search(affiliate_domain):
            if a.create_date:
                m = a.create_date.strftime('%b')
                monthly_growth[m] += 1
        growth_data = [monthly_growth[m] for m in months]
        growth_active = sum(1 for v in growth_data if v > 0)

        # 3. Affiliate Distribution (Pie)
        type_groups = affiliate_env.read_group([], ['affiliate_type'], ['affiliate_type'])
        dist_labels = [str(g['affiliate_type']).capitalize() if g['affiliate_type'] else 'None' for g in type_groups]
        dist_data = [g['affiliate_type_count'] for g in type_groups]

        # 4. Commission Status (Donut)
        status_groups = commission_env.read_group([], ['state'], ['state'])
        stat_labels = [str(g['state']).capitalize() if g['state'] else 'Draft' for g in status_groups]
        stat_data = [g['state_count'] for g in status_groups]

        # 5. Top 10 Affiliates (Horizontal Bar)
        all_affiliates = affiliate_env.search(affiliate_domain)
        top_10 = all_affiliates.sorted(key=lambda a: a.wallet_balance, reverse=True)[:10]
        top_10_names = [a.name or 'Unknown' for a in top_10]
        top_10_sales = []
        for a in top_10:
            top_10_sales.append(sum(commission_env.search([('affiliate_id', '=', a.id)]).mapped('sale_amount')))

        # Tables - Recent Transactions
        recent_txns = commission_env.search(commission_domain, order='create_date desc', limit=limit, offset=offset)
        total_txns = commission_env.search_count(commission_domain)

        txns_list = [{
            'id': c.id,
            'date': c.create_date.strftime('%Y-%m-%d') if c.create_date else '',
            'affiliate': c.affiliate_id.name or '',
            'customer': c.customer_id.name if c.customer_id else '',
            'order': c.order_id.name if c.order_id else '',
            'sales_amount': f"{c.sale_amount:.2f}",
            'commission': f"{c.commission_amount:.2f}",
            'status': c.state.capitalize() if c.state else 'Draft',
        } for c in recent_txns]

        # Tables - Top Affiliates
        top_affiliates_list = [{
            'rank': i + 1,
            'id': a.id,
            'name': a.name,
            'code': a.referral_code,
            'wallet': f"{a.wallet_balance:.2f}",
            'status': a.state.capitalize() if a.state else 'Draft'
        } for i, a in enumerate(top_10)]

        # Recent Activities (unique ids required for Owl t-foreach keys)
        recent_affiliates = affiliate_env.search(affiliate_domain, order='create_date desc', limit=5)
        recent_commissions = commission_env.search(commission_domain, order='create_date desc', limit=5)

        activities = []
        for a in recent_affiliates:
            activities.append({
                'id': f'affiliate-{a.id}',
                'date': a.create_date,
                'date_str': a.create_date.strftime('%Y-%m-%d %H:%M') if a.create_date else '',
                'msg': f"Affiliate Created: {a.name}"
            })
        for c in recent_commissions:
            activities.append({
                'id': f'commission-{c.id}',
                'date': c.create_date,
                'date_str': c.create_date.strftime('%Y-%m-%d %H:%M') if c.create_date else '',
                'msg': f"Commission Generated: {c.commission_amount} for {c.affiliate_id.name}"
            })
        activities = sorted(activities, key=lambda x: x['date'] or fields.Datetime.now(), reverse=True)[:10]
        for a in activities:
            a.pop('date', None)

        return {
            'executive_summary': [],
            'smart_alerts': [],
            'kpi': {
                'total_affiliates': len(affiliates),
                'active_affiliates': len(affiliates.filtered(lambda a: a.state == 'active')),
                'top_affiliate': top_10[0].name if top_10 else 'N/A',
                'pending_commission': f"{currency.symbol}{pending_comm:.2f}",
                'paid_commission': f"{currency.symbol}{paid_comm:.2f}",
                'wallet_balance': f"{currency.symbol}{wallet_balance:.2f}",
                'total_sales': f"{currency.symbol}{total_sales:.2f}",
                'total_comm_generated': f"{currency.symbol}{total_comm:.2f}",
            },
            'charts': {
                'monthly_sales': {'labels': months, 'data': sales_data, 'has_data': any(sales_data),
                                  'active_points': sales_active},
                'monthly_comm': {'labels': months, 'data': comm_data, 'has_data': any(comm_data)},
                'growth': {'labels': months, 'data': growth_data, 'has_data': any(growth_data),
                           'active_points': growth_active},
                'distribution': {'labels': dist_labels, 'data': dist_data, 'has_data': bool(dist_data),
                                 'active_points': len(dist_data)},
                'status': {'labels': stat_labels, 'data': stat_data, 'has_data': bool(stat_data),
                           'active_points': len(stat_data)},
                'top_10': {'labels': top_10_names, 'data': top_10_sales, 'has_data': bool(top_10_names),
                           'active_points': len(top_10_names)},
            },
            'tables': {
                'txns': txns_list,
                'total_txns': total_txns,
                'top_affiliates': top_affiliates_list,
                'activities': activities
            }
        }