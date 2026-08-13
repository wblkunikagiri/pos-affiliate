/** @odoo-module **/

import { registry } from "@web/core/registry";
import { Component, onWillStart, useState, useRef, useEffect } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { loadJS } from "@web/core/assets";
import { standardActionServiceProps } from "@web/webclient/actions/action_service";


export class PosAffiliateDashboard extends Component {
    static template = "wbl_pos_affiliate.Dashboard";
    static props = { ...standardActionServiceProps };

    setup() {
        this.action = useService("action");
        this.orm = useService("orm");

        this.state = useState({
            kpi: {}, charts: {}, tables: { txns: [], top_affiliates: [], activities: [], total_txns: 0 },
            executive_summary: [], smart_alerts: [],
            filter: 'last_30_days', search: '', page: 1, limit: 10,
            isLoading: true
        });

        this.chartRefs = {
            monthly_sales: useRef("chart_monthly_sales"),
            monthly_comm: useRef("chart_monthly_comm"),
            growth: useRef("chart_growth"),
            distribution: useRef("chart_distribution"),
            status: useRef("chart_status"),
            top_10: useRef("chart_top_10"),
        };
        this.charts = {};

        onWillStart(async () => {
            await loadJS("/web/static/lib/Chart/Chart.js");
            await this.loadData();
        });

        useEffect(() => {
            if (!this.state.isLoading) {
                this.renderCharts();
            }
        }, () => [this.state.charts]);
    }

    async loadData() {
        this.state.isLoading = true;
        try {
            const offset = (this.state.page - 1) * this.state.limit;
            const res = await this.orm.call("pos.affiliate.dashboard", "get_dashboard_data", [], {
                filter_date: this.state.filter, search_term: this.state.search, offset, limit: this.state.limit
            });
            Object.assign(this.state, res);
        } finally {
            this.state.isLoading = false;
        }
    }

    async onFilterChange(ev) { this.state.filter = ev.target.value; this.state.page = 1; await this.loadData(); }
    async onSearch(ev) { if (ev.key === 'Enter') { this.state.search = ev.target.value; this.state.page = 1; await this.loadData(); } }
    async prevPage() { if (this.state.page > 1) { this.state.page--; await this.loadData(); } }
    async nextPage() { if (this.state.page * this.state.limit < this.state.tables.total_txns) { this.state.page++; await this.loadData(); } }

    openAction(actionName) {
        this.action.doAction(`wbl_pos_affiliate.${actionName}`);
    }

    exportCsv() {
        if (!this.state.tables.txns.length) return;
        const headers = Object.keys(this.state.tables.txns[0]).join(",");
        const rows = this.state.tables.txns.map(t => Object.values(t).map(v => `"${v}"`).join(",")).join("\n");
        const blob = new Blob([headers + "\n" + rows], { type: 'text/csv' });
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement("a");
        a.href = url; a.download = "transactions.csv"; a.click();
    }

    renderCharts() {
        if (typeof Chart === "undefined") return;
        const colors = ['#6366F1', '#10B981', '#F59E0B', '#8B5CF6', '#3B82F6', '#EF4444'];

        const createChart = (key, type, label, chartData, isPie = false, indexAxis = 'x') => {
            if (this.charts[key]) this.charts[key].destroy();
            if (!chartData || !chartData.has_data) return;

            const ref = this.chartRefs[key].el;
            if (!ref) return;
            this.charts[key] = new Chart(ref, {
                type,
                data: {
                    labels: chartData.labels,
                    datasets: [{
                        label,
                        data: chartData.data,
                        backgroundColor: isPie ? colors : (key === 'top_10' ? '#4F46E5' : '#6366F1'),
                        borderColor: 'transparent',
                        borderWidth: 0,
                        borderRadius: isPie ? 0 : 8,
                        borderSkipped: false,
                        fill: type === 'line',
                        tension: 0.4
                    }]
                },
                options: {
                    responsive: true,
                    maintainAspectRatio: false,
                    ...(type === 'bar' ? { indexAxis: indexAxis } : {}),
                    plugins: {
                        legend: { display: isPie, position: 'bottom' },
                        tooltip: { backgroundColor: '#111827', padding: 12, cornerRadius: 8 }
                    },
                    scales: isPie ? {} : {
                        x: { grid: { display: false }, border: { display: false }, ticks: { font: { family: 'Inter', size: 11 }, color: '#6B7280' } },
                        y: { display: false, grid: { display: false } }
                    }
                }
            });
        };

        const c = this.state.charts;

        if (c.monthly_sales) createChart('monthly_sales', 'bar', 'Sales', c.monthly_sales);
        if (c.monthly_comm) createChart('monthly_comm', 'bar', 'Commission', c.monthly_comm);
        if (c.growth) createChart('growth', 'bar', 'Affiliates', c.growth);
        if (c.distribution) createChart('distribution', 'doughnut', 'Types', c.distribution, true);
        if (c.status) createChart('status', 'doughnut', 'Status', c.status, true);
        if (c.top_10) createChart('top_10', 'bar', 'Sales', c.top_10, false, 'y'); // Horizontal bar
    }
}

registry.category("actions").add("wbl_pos_affiliate.dashboard", PosAffiliateDashboard);