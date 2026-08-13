/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";

export class AffiliateWalletPopup extends Component {
    static template = "wbl_pos_affiliate.AffiliateWalletPopup";
    static components = { Dialog };
    static props = {
        close: Function,
        affiliateId: { type: Number, optional: true },
        affiliate: { type: Object, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.state = useState({
            loading: true,
            name: this.props.affiliate ? this.props.affiliate.name : "",
            referral_code: this.props.affiliate ? this.props.affiliate.referral_code : "",
            wallet_balance: this.props.affiliate ? this.props.affiliate.wallet_balance : 0,
        });

        onWillStart(() => this.loadAffiliate());
    }

    async loadAffiliate() {
        const affiliateId = this.props.affiliateId || (this.props.affiliate && this.props.affiliate.id);

        if (!affiliateId) {
            this.state.loading = false;
            return;
        }

        try {
            const [record] = await this.orm.read(
                "pos.affiliate.partner",
                [affiliateId],
                ["name", "referral_code", "wallet_balance"]
            );

            if (record) {
                this.state.name = record.name;
                this.state.referral_code = record.referral_code;
                this.state.wallet_balance = record.wallet_balance;
            }
        } catch (error) {

        } finally {
            this.state.loading = false;
        }
    }

    close() {
        this.props.close();
    }
}