/** @odoo-module **/

import { useState, onWillDestroy } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { useService } from "@web/core/utils/hooks";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";
import { AffiliateWalletPopup } from "@wbl_pos_affiliate/js/affiliate_wallet_popup";

function extractId(value) {
    if (!value) {
        return false;
    }
    if (Array.isArray(value)) {
        return value[0] || false;
    }
    if (typeof value === "object") {
        return value.id || false;
    }
    return value;
}

patch(ControlButtons.prototype, {
    setup() {
        super.setup();

        this.orm = this.orm || useService("orm");
        this.dialog = this.dialog || useService("dialog");
        this.notification = this.notification || useService("notification");
        this._walletState = useState({
            partnerId: null,
            affiliate: null,
            loading: false,
        });

        this._walletDestroyed = false;
        onWillDestroy(() => {
            this._walletDestroyed = true;
        });
    },

    get currentCashierPartnerId() {
        const getCashier = this.pos && this.pos.get_cashier;
        const cashier = typeof getCashier === "function" ? this.pos.get_cashier() : this.pos.cashier;

        if (!cashier) {
            return false;
        }

        return (
            extractId(cashier.partner_id) ||
            extractId(cashier.user_id && cashier.user_id.partner_id) ||
            extractId(cashier.work_contact_id) ||
            false
        );
    },

    get showWalletButton() {
        const partnerId = this.currentCashierPartnerId;

        if (!partnerId) {
            return false;
        }

        if (this._walletState.partnerId !== partnerId && !this._walletState.loading) {
            this._loadAffiliateForCashier(partnerId);
        }

        return Boolean(this._walletState.affiliate);
    },

    async _loadAffiliateForCashier(partnerId) {
        this._walletState.loading = true;
        try {
            const records = await this.orm.searchRead(
                "pos.affiliate.partner",
                [["partner_id", "=", partnerId]],
                ["id", "name", "referral_code", "wallet_balance"],
                { limit: 1 }
            );

            if (this._walletDestroyed) {
                return;
            }

            this._walletState.partnerId = partnerId;
            this._walletState.affiliate = records.length ? records[0] : null;
        } catch (error) {
            if (!this._walletDestroyed) {
                this._walletState.partnerId = partnerId;
                this._walletState.affiliate = null;
            }
        } finally {
            if (!this._walletDestroyed) {
                this._walletState.loading = false;
            }
        }
    },

    async onClickWallet() {
        const partnerId = this.currentCashierPartnerId;

        if (!partnerId) {
            this.notification.add("No cashier is currently logged in.", { type: "warning" });
            return;
        }

        let affiliate = this._walletState.affiliate;

        if (!affiliate || this._walletState.partnerId !== partnerId) {
            try {
                const records = await this.orm.searchRead(
                    "pos.affiliate.partner",
                    [["partner_id", "=", partnerId]],
                    ["id", "name", "referral_code", "wallet_balance"],
                    { limit: 1 }
                );
                affiliate = records.length ? records[0] : null;

                if (!this._walletDestroyed) {
                    this._walletState.partnerId = partnerId;
                    this._walletState.affiliate = affiliate;
                }
            } catch (error) {
                this.notification.add("Could not load wallet information. Please try again.", {
                    type: "danger",
                });
                return;
            }
        }

        if (!affiliate) {
            this.notification.add("No affiliate/wallet is linked to the current cashier.", {
                type: "warning",
            });
            return;
        }

        this.dialog.add(AffiliateWalletPopup, { affiliateId: affiliate.id, affiliate });
    },
});