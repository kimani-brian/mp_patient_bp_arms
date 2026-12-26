/** @odoo-module **/

import { patch } from "@web/core/utils/patch";
import { useRef, useState } from "@odoo/owl";
import { AcsHmsEvaluation } from "@acs_hms/components/views/hms_evaluation";
import { AcsEvaluationGraph } from "@acs_hms/components/common/eva_charts";

patch(AcsEvaluationGraph.prototype, {
    // The threshold only scales the chart colour; 200 suited mg/dl, ~11 is the same level in mmol/L.
    async acsRenderRBSChart(container, startDate, endDate, chartBackendData, evaluationChartColor, theme) {
        await this.acsLineChartValue(
            container,
            () => chartBackendData.getEvolutionGraphData("rbs_reading", "acs_rbs_name", startDate, endDate),
            { label: "Blood Sugar", color: evaluationChartColor || "#985184", threshold: 11, theme: theme }
        );
    },

    async acsRenderSystolicBPRightChart(container, startDate, endDate, chartBackendData, evaluationChartColor, theme) {
        await this.acsLineChartValue(
            container,
            () => chartBackendData.getEvolutionGraphData("systolic_bp_right", "mmHg", startDate, endDate),
            { label: "Systolic BP (Right Arm)", color: evaluationChartColor || "#985184", threshold: 200, theme: theme }
        );
    },

    async acsRenderDiastolicBPRightChart(container, startDate, endDate, chartBackendData, evaluationChartColor, theme) {
        await this.acsLineChartValue(
            container,
            () => chartBackendData.getEvolutionGraphData("diastolic_bp_right", "mmHg", startDate, endDate),
            { label: "Diastolic BP (Right Arm)", color: evaluationChartColor || "#985184", threshold: 120, theme: theme }
        );
    },
});

patch(AcsHmsEvaluation.prototype, {
    setup() {
        super.setup(...arguments);
        this.acsSystolicBpRightChartContainer = useRef("acsSystolicBpRightChartContainer");
        this.acsDiastolicBpRightChartContainer = useRef("acsDiastolicBpRightChartContainer");
        this.mpBpArms = useState({ hideLeft: false, hideRight: false });
    },

    async acsRenderAllCharts() {
        await super.acsRenderAllCharts(...arguments);
        try {
            const { startDate, endDate, evaluationChartColor, evaluationTheme } = this.state;
            await this.evaluationGraph.acsRenderSystolicBPRightChart(
                this.acsSystolicBpRightChartContainer.el, startDate, endDate,
                this.chartBackendData, evaluationChartColor, evaluationTheme);
            await this.evaluationGraph.acsRenderDiastolicBPRightChart(
                this.acsDiastolicBpRightChartContainer.el, startDate, endDate,
                this.chartBackendData, evaluationChartColor, evaluationTheme);

            const hasData = async (...fields) => {
                for (const field of fields) {
                    const res = await this.chartBackendData.getEvolutionGraphData(field, "mmHg", startDate, endDate);
                    if (res && res.labels && res.labels.length) {
                        return true;
                    }
                }
                return false;
            };
            const left = await hasData("systolic_bp", "diastolic_bp");
            const right = await hasData("systolic_bp_right", "diastolic_bp_right");
            // Only hide an arm's charts when the other arm has readings.
            this.mpBpArms.hideLeft = right && !left;
            this.mpBpArms.hideRight = left && !right;
        } catch (err) {
            console.error("Error rendering right arm BP charts:", err);
        }
    },
});
