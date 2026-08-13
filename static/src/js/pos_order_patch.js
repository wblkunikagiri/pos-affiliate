/** @odoo-module **/

import { PosOrder } from "@point_of_sale/app/models/pos_order";
import { PosOrderline } from "@point_of_sale/app/models/pos_order_line";
import { PosStore } from "@point_of_sale/app/services/pos_store";
import { patch } from "@web/core/utils/patch";

patch(PosOrder.prototype, {
    setup() {
        super.setup(...arguments);
        this.affiliate_ids = this.affiliate_ids || [];
        this.affiliate_plans = this.affiliate_plans || [];
    },

    serializeForORM(opts = {}) {
        const json = super.serializeForORM(opts);
        if (this.affiliate_ids && this.affiliate_ids.length > 0) {
            json.affiliate_ids = this.affiliate_ids.map(a => (a && typeof a === 'object' ? a.id : a));
        } else if (this.affiliate_id) {
            json.affiliate_id = (typeof this.affiliate_id === 'object') ? this.affiliate_id.id : this.affiliate_id;
        }
        return json;
    },

    removeOrderline(line) {
        super.removeOrderline(line);
        if (window._wbl_pos_store && !this._is_evaluating_loyalty) {
            window._wbl_pos_store.evaluateAffiliateLoyalty(this);
        }
    }
});

patch(PosStore.prototype, {
    setup() {
        super.setup(...arguments);
        window._wbl_pos_store = this;
    },

    _clearAffiliateLineDiscount(order, planId, keepLine) {
        for (const line of order.lines) {
            const appliesToThisPlan = planId === undefined || line.affiliate_plan_id === planId;
            if (line === keepLine || !appliesToThisPlan) {
                continue;
            }
            if (line.is_affiliate_discounted || line.is_affiliate_fixed_discounted) {
                line.setDiscount(0);
                line.is_affiliate_discounted = false;
                line.is_affiliate_fixed_discounted = false;
                line.affiliate_plan_id = null;
            }
        }
    },

    async evaluateAffiliateLoyalty(order) {
        if (!order) return;
        if (order._is_evaluating_loyalty) return;
        order._is_evaluating_loyalty = true;

        try {
            if (!order.affiliate_plans || order.affiliate_plans.length === 0) {
                const rewardLines = order.lines.filter(l => l.is_affiliate_reward_line);
                for (const line of rewardLines) {
                    order.removeOrderline(line);
                }
                this._clearAffiliateLineDiscount(order, undefined, null);
                return;
            }

            const baseTotal = order.lines.reduce((sum, line) => {
                return sum + (line.is_affiliate_reward_line ? 0 : line.priceIncl);
            }, 0);

            const eligibleLines = order.lines.filter(
                l => !l.is_affiliate_reward_line && !l.combo_parent_id && l.price_unit > 0
            );
            const targetLine = eligibleLines.length ? eligibleLines[eligibleLines.length - 1] : null;

            for (const plan of order.affiliate_plans) {
                const existingRewardLines = order.lines.filter(l => l.is_affiliate_reward_line && l.affiliate_plan_id === plan.id);

                if (baseTotal >= plan.min_order_amount) {

                    this._clearAffiliateLineDiscount(order, plan.id, targetLine);

                    if (targetLine && plan.discount_type === "percentage" && plan.discount_percentage > 0) {
                        targetLine.setDiscount(plan.discount_percentage);
                        targetLine.is_affiliate_discounted = true;
                        targetLine.affiliate_plan_id = plan.id;
                    } else if (targetLine && plan.discount_type === "fixed" && plan.fixed_discount > 0) {

                        const lineTotal = targetLine.priceInclNoDiscount;
                        if (lineTotal > 0) {
                            const cappedAmount = Math.min(plan.fixed_discount, lineTotal);
                            const equivalentPercentage = (cappedAmount / lineTotal) * 100;
                            targetLine.setDiscount(equivalentPercentage);
                            targetLine.is_affiliate_fixed_discounted = true;
                            targetLine.affiliate_plan_id = plan.id;
                        }
                    } else if (plan.discount_type === "free_product" && plan.free_product_id && plan.free_product_id.length > 0) {
                        if (existingRewardLines.length === 0) {
                            for (const productId of plan.free_product_id) {
                                const product = this.models["product.product"].get(productId);
                                if (product) {
                                    const line = await this.addLineToCurrentOrder({
                                        product_id: product,
                                        product_tmpl_id: product.product_tmpl_id,
                                        price_unit: 0,
                                        qty: 1,
                                    }, { merge: false });
                                    if (line) {
                                        line.is_affiliate_reward_line = true;
                                        line.affiliate_plan_id = plan.id;
                                        line.full_product_name = "Affiliate Loyalty Reward: " + product.display_name;
                                    }
                                }
                            }
                        }
                    }
                } else {
                    for (const line of existingRewardLines) {
                        order.removeOrderline(line);
                    }
                    this._clearAffiliateLineDiscount(order, plan.id, null);
                }
            }
        } catch (e) {
        } finally {
            order._is_evaluating_loyalty = false;
        }
    },

    async addLineToOrder(vals, order, opts, configure) {
        const line = await super.addLineToOrder(vals, order, opts, configure);
        if (order && !order._is_evaluating_loyalty && (!line || !line.is_affiliate_reward_line)) {
            this.evaluateAffiliateLoyalty(order);
        }
        return line;
    },

    async pay() {
        const currentOrder = this.getOrder();
        if (currentOrder && !currentOrder._is_evaluating_loyalty) {
            await this.evaluateAffiliateLoyalty(currentOrder);
        }
        return super.pay(...arguments);
    }
});

patch(PosOrderline.prototype, {
    setQuantity(quantity, keep_price) {
        super.setQuantity(quantity, keep_price);
        if (this.order && !this.order._is_evaluating_loyalty && !this.is_affiliate_reward_line) {
            if (window._wbl_pos_store) {
                window._wbl_pos_store.evaluateAffiliateLoyalty(this.order);
            }
        }
    },
    setUnitPrice(price) {
        super.setUnitPrice(price);
        if (this.order && !this.order._is_evaluating_loyalty && !this.is_affiliate_reward_line) {
            if (window._wbl_pos_store) {
                window._wbl_pos_store.evaluateAffiliateLoyalty(this.order);
            }
        }
    }
});