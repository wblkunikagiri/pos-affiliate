/** @odoo-module **/

import { Component, useState, onWillStart } from "@odoo/owl";
import { patch } from "@web/core/utils/patch";
import { Dialog } from "@web/core/dialog/dialog";
import { useService } from "@web/core/utils/hooks";
import { Dropdown } from "@web/core/dropdown/dropdown";
import { DropdownItem } from "@web/core/dropdown/dropdown_item";
import { ConfirmationDialog } from "@web/core/confirmation_dialog/confirmation_dialog";
import { ControlButtons } from "@point_of_sale/app/screens/product_screen/control_buttons/control_buttons";

const AFFILIATE_TYPE_LABELS = {
    customer: "Customer",
    employee: "Employee",
    vendor: "Vendor",
};

const AFFILIATE_TYPE_OPTIONS = [
    { value: "customer", label: "Customer" },
    { value: "employee", label: "Employee" },
    { value: "vendor", label: "Vendor" },
];


export class AffiliatePopup extends Component {
    static template = "wbl_pos_affiliate.AffiliatePopup";
    static components = { Dialog, Dropdown, DropdownItem };
    static props = {
        close: Function,
        getPayload: { type: Function, optional: true },
        isMulti: { type: Boolean, optional: true },
        selectedIds: { type: Array, optional: true },
    };

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.dialog = useService("dialog");
        this.pos = useService("pos");

        this.state = useState({
            loading: true,
            searchTerm: "",
            affiliates: [],
            opening: false,
            selectedIds: new Set(this.props.selectedIds || []),
        });

        onWillStart(async () => {
            this.settings = await this.orm.call("pos.affiliate.partner", "get_affiliate_settings", []);
            await this.loadAffiliates();
        });
    }

    async loadAffiliates() {
        this.state.loading = true;
        try {
            let domain = [];
            if (this.settings.require_affiliate_approval) {
                domain = [["state", "=", "approved"]];
            }
            const records = await this.orm.searchRead(
                "pos.affiliate.partner",
                domain,
                ["id", "name", "affiliate_type", "phone", "email", "referral_code", "partner_id", "plan_id"]
            );
            this.state.affiliates = records.map((rec) => this.decorateAffiliate(rec));
        } catch (error) {
            this.state.affiliates = [];
        } finally {
            this.state.loading = false;
        }
    }

    async isReuseBlocked(affiliates) {
        if (!this.settings.one_time_referral) {
            return false;
        }

        const order = this.pos.getOrder();
        const partner = order && order.getPartner ? order.getPartner() : null;

        if (!partner) {
            this.notification.add(
                "Please select a customer before applying a referral code.",
                { type: "danger" }
            );
            return true;
        }

        const affiliateIds = affiliates.map((a) => a.id);

        const alreadyUsed = await this.orm.call(
            "pos.affiliate.partner",
            "check_referral_reuse",
            [affiliateIds, partner.id]
        );

        if (alreadyUsed && alreadyUsed.length > 0) {
            this.notification.add(
                `This referral code has already been used by you (${alreadyUsed.join(", ")}).`,
                { type: "danger" }
            );
            return true;
        }

        return false;
    }

    decorateAffiliate(rec) {
        return {
            ...rec,
            affiliate_type_label:
                AFFILIATE_TYPE_LABELS[rec.affiliate_type] || rec.affiliate_type,
        };
    }

    get filteredAffiliates() {
        const term = (this.state.searchTerm || "").trim().toLowerCase();
        if (!term) {
            return this.state.affiliates;
        }
        return this.state.affiliates.filter((affiliate) => {
            return (
                (affiliate.name && affiliate.name.toLowerCase().includes(term)) ||
                (affiliate.phone && affiliate.phone.toLowerCase().includes(term)) ||
                (affiliate.email && affiliate.email.toLowerCase().includes(term)) ||
                (affiliate.referral_code &&
                    affiliate.referral_code.toLowerCase().includes(term))
            );
        });
    }

    async selectAffiliate(affiliate) {
        if (!this.props.isMulti) {
            if (await this.isReuseBlocked([affiliate])) {
                return;
            }
            if (this.props.getPayload) {
                this.props.getPayload([affiliate]);
            }
            this.props.close();
            return;
        }

        if (this.state.selectedIds.has(affiliate.id)) {
            this.state.selectedIds.delete(affiliate.id);
        } else {
            this.state.selectedIds.add(affiliate.id);
        }
    }

    async confirmSelection() {
        const selected = this.state.affiliates.filter(a => this.state.selectedIds.has(a.id));
        if (await this.isReuseBlocked(selected)) {
            return;
        }
        if (this.props.getPayload) {
            this.props.getPayload(selected);
        }
        this.props.close();
    }

    cancel() {
        this.props.close();
    }

    async refreshAffiliates() {
        await this.loadAffiliates();
    }


    openCreateForm() {
        if (this.state.opening) {
            return;
        }
        this.state.opening = true;

        this.dialog.add(CreateAffiliatePopup, {
            onCreated: async (affiliate) => {
                await this.refreshAffiliates();
                this.selectAffiliate(this.decorateAffiliate(affiliate));
            },
        }, {
            onClose: () => {
                this.state.opening = false;
            },
        });
    }

    async editAffiliate(affiliate) {
        this.dialog.add(CreateAffiliatePopup, {
            affiliate: affiliate,
            onCreated: async (updatedAffiliate) => {
                await this.refreshAffiliates();
            },
        });
    }

    deleteAffiliate(affiliate) {
        this.dialog.add(ConfirmationDialog, {
            title: "Delete Affiliate",
            body: `Are you sure you want to delete the affiliate "${affiliate.name}"?`,
            confirm: async () => {
                try {
                    await this.orm.unlink("pos.affiliate.partner", [affiliate.id]);
                    await this.refreshAffiliates();
                    this.notification.add("Affiliate deleted successfully.", { type: "success" });
                } catch (error) {
                    this.notification.add("Could not delete affiliate. It might be linked to existing records.", { type: "danger" });
                }
            },
        });
    }
}


export class CreateAffiliatePopup extends Component {
    static template = "wbl_pos_affiliate.CreateAffiliatePopup";
    static components = { Dialog };
    static props = {
        close: Function,
        onCreated: { type: Function, optional: true },
        affiliate: { type: Object, optional: true },
    };

    affiliateTypeOptions = AFFILIATE_TYPE_OPTIONS;

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");
        this.dialog = useService("dialog");

        this.state = useState({
            loadingPlans: true,
            saving: false,

            name: this.props.affiliate ? this.props.affiliate.name : "",
            affiliate_type: this.props.affiliate ? this.props.affiliate.affiliate_type : "",
            description: "",

            // read-only details
            email: "",
            phone: "",
            referral_code: "",
            joining_date: "",
            wallet_balance: 0,

            plans: [],
            planSearchTerm: "",
            planResults: [],
            showPlanDropdown: false,
            selectedPlan: null,

            partnerSearchTerm: "",
            partnerResults: [],
            partnerSearching: false,
            showPartnerDropdown: false,
            selectedPartner: null,
            creatingPartner: false,
        });

        this._partnerSearchTimeout = null;

        onWillStart(async () => {
            await this.loadPlans();
            if (this.props.affiliate) {
                try {
                    const [record] = await this.orm.read(
                        "pos.affiliate.partner", 
                        [this.props.affiliate.id], 
                        [
                            "description", "plan_id", "partner_id",
                            "email", "phone", "referral_code", "joining_date",
                            "wallet_balance"
                        ]
                    );
                    if (record) {
                        this.state.description = record.description || "";
                        this.state.email = record.email || "";
                        this.state.phone = record.phone || "";
                        this.state.referral_code = record.referral_code || "";
                        this.state.joining_date = record.joining_date || "";
                        this.state.wallet_balance = record.wallet_balance || 0;

                        if (record.plan_id) {
                            this.state.selectedPlan = { id: record.plan_id[0], name: record.plan_id[1] };
                            this.state.planSearchTerm = record.plan_id[1];
                        }
                        if (record.partner_id) {
                            this.state.selectedPartner = { id: record.partner_id[0], display_name: record.partner_id[1] };
                            this.state.partnerSearchTerm = record.partner_id[1];
                        }
                    }
                } catch (e) {
                }
            }
        });
    }

    async loadPlans() {
        this.state.loadingPlans = true;
        try {
            let plans = await this.orm.searchRead(
                "pos.affiliate.plan",
                [["is_active", "=", true]],
                ["id", "name"]
            );
            if (!plans.length) {

                plans = await this.orm.searchRead(
                    "pos.affiliate.plan",
                    [],
                    ["id", "name"]
                );
            }
            this.state.plans = plans;
        } catch (error) {
            this.state.plans = [];
        } finally {
            this.state.loadingPlans = false;
        }
    }

    onPartnerInput(ev) {
        const term = ev.target.value;
        this.state.partnerSearchTerm = term;
        this.state.selectedPartner = null;
        this.state.showPartnerDropdown = true;

        if (this._partnerSearchTimeout) {
            clearTimeout(this._partnerSearchTimeout);
        }

        this._partnerSearchTimeout = setTimeout(() => {
            this.searchPartners(term.trim());
        }, 300);
    }

    onPartnerFocus() {
        this.state.showPartnerDropdown = true;

        if (!this.state.partnerResults.length && !this.state.partnerSearching) {
            this.searchPartners(this.state.partnerSearchTerm.trim());
        }
    }

    async searchPartners(term) {
        this.state.partnerSearching = true;
        try {
            const results = await this.orm.call(
                "res.partner",
                "name_search",
                [],
                { name: term || "", limit: 40 }
            );
            this.state.partnerResults = results.map(([id, display_name]) => ({
                id,
                display_name,
            }));
        } catch (error) {
            this.state.partnerResults = [];
        } finally {
            this.state.partnerSearching = false;
        }
    }

    selectPartner(partner) {
        this.state.selectedPartner = partner;
        this.state.partnerSearchTerm = partner.display_name;
        this.state.partnerResults = [];
        this.state.showPartnerDropdown = false;
    }

    clearSelectedPartner() {
        this.state.selectedPartner = null;
        this.state.partnerSearchTerm = "";
        this.state.partnerResults = [];
        this.state.showPartnerDropdown = false;
    }

    closePartnerDropdown() {
        setTimeout(() => {
            this.state.showPartnerDropdown = false;
        }, 150);
    }


    async createPartnerQuick() {
        const name = (this.state.partnerSearchTerm || "").trim();
        if (!name || this.state.creatingPartner) {
            return;
        }

        this.state.creatingPartner = true;
        try {
            const [newId] = await this.orm.create("res.partner", [{ name }]);
            const partner = { id: newId, display_name: name };
            this.selectPartner(partner);
            this.notification.add(`Customer "${name}" created.`, { type: "success" });
        } catch (error) {
            this.notification.add("Could not create the customer. Please try again.", {
                type: "danger",
            });
        } finally {
            this.state.creatingPartner = false;
        }
    }

    filterPlans(term) {
        const clean = (term || "").trim().toLowerCase();
        if (!clean) {
            return this.state.plans;
        }
        return this.state.plans.filter(
            (plan) => plan.name && plan.name.toLowerCase().includes(clean)
        );
    }

    onPlanInput(ev) {
        const term = ev.target.value;
        this.state.planSearchTerm = term;
        this.state.selectedPlan = null;
        this.state.showPlanDropdown = true;
        this.state.planResults = this.filterPlans(term);
    }

    onPlanFocus() {
        this.state.showPlanDropdown = true;
        this.state.planResults = this.filterPlans(this.state.planSearchTerm);
    }

    selectPlanOption(plan) {
        this.state.selectedPlan = plan;
        this.state.planSearchTerm = plan.name;
        this.state.planResults = [];
        this.state.showPlanDropdown = false;
    }

    clearSelectedPlan() {
        this.state.selectedPlan = null;
        this.state.planSearchTerm = "";
        this.state.planResults = [];
        this.state.showPlanDropdown = false;
    }

    closePlanDropdown() {
        setTimeout(() => {
            this.state.showPlanDropdown = false;
        }, 150);
    }

    openCreatePlanPopup() {
        this.dialog.add(CreatePlanPopup, {
            onCreated: (plan) => {
                this.state.plans.push(plan);
                this.selectPlanOption(plan);
            },
        });
    }

    onAffiliateTypeChange(ev) {
        this.state.affiliate_type = ev.target.value;
    }

    cancel() {
        this.props.close();
    }

    async createAffiliate() {
        if (this.state.saving) {
            return;
        }

        const name = (this.state.name || "").trim();

        if (!name) {
            this.notification.add("Please enter a name for the affiliate.", {
                type: "danger",
            });
            return;
        }
        if (!this.state.selectedPartner) {
            this.notification.add("Please select a customer/contact.", {
                type: "danger",
            });
            return;
        }
        if (!this.state.affiliate_type) {
            this.notification.add("Please select an affiliate type.", {
                type: "danger",
            });
            return;
        }
        if (!this.state.selectedPlan) {
            this.notification.add("Please select a plan.", {
                type: "danger",
            });
            return;
        }

        this.state.saving = true;
        try {
            const vals = {
                name,
                partner_id: this.state.selectedPartner.id,
                affiliate_type: this.state.affiliate_type,
                plan_id: this.state.selectedPlan.id,
                description: this.state.description || false,
            };

            let targetId;
            if (this.props.affiliate) {
                await this.orm.write("pos.affiliate.partner", [this.props.affiliate.id], vals);
                targetId = this.props.affiliate.id;
            } else {
                const [newId] = await this.orm.create("pos.affiliate.partner", [vals]);
                targetId = newId;
            }

            const [record] = await this.orm.read(
                "pos.affiliate.partner",
                [targetId],
                ["id", "name", "affiliate_type", "phone", "email", "referral_code", "partner_id"]
            );

            this.notification.add(
                this.props.affiliate ? `Affiliate "${record.name}" updated successfully.` : `Affiliate "${record.name}" created successfully.`, 
                { type: "success" }
            );

            this.props.close();

            if (this.props.onCreated) {
                await this.props.onCreated(record);
            }
        } catch (error) {
            this.notification.add(
                this.props.affiliate ? "Could not update the affiliate. Please check the details and try again." : "Could not create the affiliate. Please check the details and try again.",
                { type: "danger" }
            );
        } finally {
            this.state.saving = false;
        }
    }
}

const COMMISSION_TYPE_OPTIONS = [
    { value: "percentage", label: "Percentage" },
    { value: "fixed", label: "Fixed" },
    { value: "slab", label: "Slab" },
    { value: "hybrid", label: "Hybrid" },
];

export class CreatePlanPopup extends Component {
    static template = "wbl_pos_affiliate.CreatePlanPopup";
    static components = {Dialog};
    static props = {
        close: Function,
        onCreated: {type: Function, optional: true},
    };

    commissionTypeOptions = COMMISSION_TYPE_OPTIONS;

    setup() {
        this.orm = useService("orm");
        this.notification = useService("notification");

        this.state = useState({
            saving: false,
            name: "",
            code: "",
            commission_type: "percentage",
            percentage: 0,
            fixed_amount: 0,
            slab_from_amount: 0,
            slab_to_amount: 0,
            slab_commission_type: "percentage",
            slab_percentage: 0,
            slab_fixed_amount: 0,
            min_commission: 0,
            max_commission: 0,
            approval_required: false,
            auto_wallet_credit: false,
        });
    }

    onCommissionTypeChange(ev) {
        this.state.commission_type = ev.target.value;
    }

    cancel() {
        this.props.close();
    }

    async createPlan() {
        if (this.state.saving) {
            return;
        }

        const name = (this.state.name || "").trim();
        if (!name) {
            this.notification.add("Please enter a name for the plan.", {
                type: "danger",
            });
            return;
        }

        this.state.saving = true;

        try {
            const vals = {
                name,
                code: this.state.code || false,
                is_active: true,
                commission_type: this.state.commission_type,
                approval_required: this.state.approval_required,
                auto_wallet_credit: this.state.auto_wallet_credit,
            };

            if (this.state.commission_type === "slab") {
                vals.slab_from_amount = this.state.slab_from_amount || 0;
                vals.slab_to_amount = this.state.slab_to_amount || 0;
                vals.slab_commission_type = this.state.slab_commission_type;

                if (this.state.slab_commission_type === "percentage") {
                    vals.slab_percentage = this.state.slab_percentage || 0;
                } else {
                    vals.slab_fixed_amount = this.state.slab_fixed_amount || 0;
                }
            } else if (this.state.commission_type === "fixed") {
                vals.fixed_amount = this.state.fixed_amount || 0;
            } else {
                vals.percentage = this.state.percentage || 0;
            }

            if (this.state.min_commission) {
                vals.min_commission = this.state.min_commission;
            }

            if (this.state.max_commission) {
                vals.max_commission = this.state.max_commission;
            }

            const [newId] = await this.orm.create(
                "pos.affiliate.plan",
                [vals]
            );

            const [record] = await this.orm.read(
                "pos.affiliate.plan",
                [newId],
                ["id", "name"]
            );

            this.notification.add(`Plan "${record.name}" created.`, {
                type: "success",
            });

            this.props.close();

            if (this.props.onCreated) {
                this.props.onCreated(record);
            }

        } catch (error) {
            this.notification.add(
                "Could not create the plan.",
                {type: "danger"}
            );
        } finally {
            this.state.saving = false;
        }
    }
}

patch(ControlButtons.prototype, {
    setup() {
        super.setup();

        this.dialog = this.dialog || useService("dialog");
        this.notification = this.notification || useService("notification");
        this.orm = this.orm || useService("orm");
    },

    get referralButtonLabel() {
        const order = this.pos.getOrder();
        if (order && order.affiliate_ids && order.affiliate_ids.length > 0) {
            if (order.affiliate_ids.length === 1) {
                return order.affiliate_ids[0].name;
            }
            return `${order.affiliate_ids.length} Affiliates`;
        }
        return "Referral";
    },

    async onClickReferral() {
        const order = this.pos.getOrder();
        const settings = await this.orm.call("pos.affiliate.partner", "get_affiliate_settings", []);
        const isMulti = settings.multiple_affiliate;

        this.dialog.add(AffiliatePopup, {
            isMulti: isMulti,
            selectedIds: (order.affiliate_ids || []).map(a => a.id),
            getPayload: async (affiliates) => {
                order.affiliate_ids = affiliates.map(a => ({
                    id: a.id,
                    name: a.name,
                    referral_code: a.referral_code,
                    plan_id: a.plan_id ? (Array.isArray(a.plan_id) ? a.plan_id[0] : a.plan_id) : null,
                }));

                if (affiliates.length > 0) {
                    if (affiliates.length === 1) {
                        this.notification.add(`Referral affiliate set: ${affiliates[0].name}`, { type: "success" });
                    } else {
                        this.notification.add(`${affiliates.length} Referral affiliates set`, { type: "success" });
                    }

                    try {
                        const planIds = affiliates.map(a => a.plan_id ? (Array.isArray(a.plan_id) ? a.plan_id[0] : a.plan_id) : null).filter(Boolean);
                        if (planIds.length > 0) {
                            const plans = await this.orm.searchRead(
                                "pos.affiliate.plan",
                                [["id", "in", planIds]],
                                ["min_order_amount", "discount_type", "discount_percentage", "fixed_discount", "free_product_id"]
                            );
                            
                            order.affiliate_plans = plans;
                            await this.pos.evaluateAffiliateLoyalty(order);
                        } else {
                            order.affiliate_plans = [];
                            await this.pos.evaluateAffiliateLoyalty(order);
                        }
                    } catch(e) {
                    }
                }
            },
        });
    },
});