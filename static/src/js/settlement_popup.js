/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { Dialog } from "@web/core/dialog/dialog";

export class SettlementPopup extends Component {
    static template = "wbl_pos_affiliate.SettlementPopup";
    static components = { Dialog };
    static props = {
        close: Function,
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            affiliates: [],
            affiliate_id: "",
            amount: "",
            remark: "",
            saving: false,
            allowNegativeWallet: false,
            minimumSettlement: 0,
        });

        onWillStart(() => Promise.all([
            this.loadAffiliates(),
            this.loadSettings(),
        ]));
    }

    async loadAffiliates() {
        try {

            this.state.affiliates = await this.orm.searchRead(
                "pos.affiliate.partner",
                [],
                ["name", "wallet_balance"]
            );
        } catch (error) {
            this.state.affiliates = [];
        }
    }

    async loadSettings() {

        try {
            const [allowNegative, minSettlement] = await Promise.all([
                this.orm.call("ir.config_parameter", "get_param", [
                    "wbl_pos_affiliate.allow_negative_wallet",
                ]),
                this.orm.call("ir.config_parameter", "get_param", [
                    "wbl_pos_affiliate.minimum_settlement",
                ]),
            ]);
            this.state.allowNegativeWallet = allowNegative === "True";
            this.state.minimumSettlement = Number(minSettlement) || 0;
        } catch (error) {
            this.state.allowNegativeWallet = false;
            this.state.minimumSettlement = 0;
        }
    }

    get walletBalance() {
        const affiliate = this.state.affiliates.find(
            (a) => a.id === Number(this.state.affiliate_id)
        );
        return affiliate ? affiliate.wallet_balance : 0;
    }

    async confirmSettlement() {
        if (!this.state.affiliate_id) {
            this.notification.add("Please select an affiliate.", {
                type: "warning",
            });
            return;
        }

        if (!this.state.amount || Number(this.state.amount) <= 0) {
            this.notification.add("Enter a valid settlement amount.", {
                type: "warning",
            });
            return;
        }

        const amount = Number(this.state.amount);
        const balance = this.walletBalance;
        const isFullPayout = Math.abs(balance - amount) < 0.005;

        if (
            this.state.minimumSettlement > 0 &&
            amount < this.state.minimumSettlement &&
            !isFullPayout
        ) {
            this.notification.add(
                `Minimum settlement amount is ${this.state.minimumSettlement}, unless you are settling the entire available balance.`,
                { type: "warning" }
            );
            return;
        }

        if (!this.state.allowNegativeWallet) {
            if (amount > balance) {
                this.notification.add(
                    `Settlement amount cannot exceed the wallet balance (${balance}).`,
                    { type: "warning" }
                );
                return;
            }

            const remaining = balance - amount;
            if (
                this.state.minimumSettlement > 0 &&
                !isFullPayout &&
                remaining > 0 &&
                remaining < this.state.minimumSettlement
            ) {
                this.notification.add(
                    `This would leave ${remaining} in the wallet, below the minimum settlement of ${this.state.minimumSettlement}. Settle a smaller amount or the full balance instead.`,
                    { type: "warning" }
                );
                return;
            }
        }

        if (this.state.saving) {
            return;
        }
        this.state.saving = true;

        try {
            await this.orm.call(
                "pos.affiliate.settlement",
                "create_pos_settlement",
                [{
                    affiliate_id: Number(this.state.affiliate_id),
                    amount: Number(this.state.amount),
                    remark: this.state.remark,
                }]
            );

            this.notification.add("Settlement created successfully.", {
                type: "success",
            });

            this.props.close();
        } catch (error) {
            const message =
                error?.data?.message || "Unable to create settlement.";
            this.notification.add(message, { type: "danger" });
        } finally {
            this.state.saving = false;
        }
    }

    close() {
        this.props.close();
    }
}