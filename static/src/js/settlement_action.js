/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { SettlementPopup } from "@wbl_pos_affiliate/js/settlement_popup";

patch(ControlButtons.prototype, {
    setup() {
        super.setup();
        this.dialog = this.dialog || useService("dialog");
    },

    onClickSettlement() {
        this.dialog.add(SettlementPopup);
    },
});