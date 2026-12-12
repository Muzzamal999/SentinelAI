export interface Alert {
  alert_id: number
  flow_id: number
  predicted_label: string
  confidence: number
  is_anomaly: boolean
  created_at: string
}

export interface FlowOut {
  flow_id: number
  features: Record<string, number>
  predicted_label: string
  confidence: number
  is_anomaly: boolean
  created_at: string
}

export interface FlowSummary {
  flow_id: number
  destination_port: number
  predicted_label: string
  confidence: number
  is_anomaly: boolean
  created_at: string
}

export interface FeatureContribution {
  feature: string
  shap_value: number
  value: number
}

export interface FlowExplainOut {
  flow_id: number
  predicted_label: string
  top_features: FeatureContribution[]
}

export interface IncidentReportOut {
  alert_id: number
  severity: 'low' | 'medium' | 'high' | 'critical'
  summary: string
  recommended_action: string
  generated_at: string
}

export interface IncidentReportListItem extends IncidentReportOut {
  flow_id: number
  predicted_label: string
  confidence: number
}

export interface ModelInfoOut {
  model_name: string
  model_type: string
  selection_metric: string
  feature_columns: string[]
  label_classes: string[]
  final_metrics: {
    accuracy: number
    precision_weighted: number
    recall_weighted: number
    f1_weighted: number
    f1_macro: number
    recall_macro: number
    attack_recall: number
  }
}

export interface StatsOut {
  total_flows: number
  benign_count: number
  attack_count: number
  anomaly_count: number
  benign_rate: number
}

export interface ConfusionCounts {
  tp: number
  fn: number
  fp: number
  tn: number
}

export interface ModelComparisonRow {
  model: string
  accuracy: number
  precision_weighted: number
  recall_weighted: number
  f1_weighted: number
  f1_macro: number
}

export interface ModelEvaluationOut {
  confusion: ConfusionCounts
  model_comparison: ModelComparisonRow[]
}
