/** @odoo-module **/

import { OrderDisplay } from "@point_of_sale/app/components/order_display/order_display";
import { patch } from "@web/core/utils/patch";

patch(OrderDisplay.prototype, {

    get affiliateDiscountAmount() {
        const lines = this.order?.lines || [];
        const total = lines.reduce((sum, line) => {
            if (line.is_affiliate_discounted || line.is_affiliate_fixed_discounted) {
                return sum + (line.priceInclNoDiscount - line.priceIncl);
            }
            return sum;
        }, 0);
        return total;
    },

    get hasAffiliateDiscount() {
        return this.affiliateDiscountAmount > 0.0001;
    },

    get currencyDisplayAffiliateDiscount() {
        return this.formatCurrency(-this.affiliateDiscountAmount);
    },
});