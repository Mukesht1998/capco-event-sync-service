export type Source = 'crm' | 'calendar'

export type FieldValue = string | boolean | string[]

export interface SourceValue {
  source: Source
  source_id: string
  value: FieldValue
}

export interface FieldResolution extends SourceValue {
  alternatives: SourceValue[]
  conflict: boolean
  note: string | null
}

export interface MatchEvidence {
  crm_id: string
  calendar_id: string
  score: number
  reasons: string[]
}

export interface SourceRecord {
  source: Source
  source_id: string
  validation_warnings: string[]
  raw_data: Record<string, unknown>
}

export interface Meeting {
  meeting_id: string
  fields: Record<string, FieldResolution>
  sources: Source[]
  source_records: SourceRecord[]
  conflict_fields: string[]
  duplicate_candidates: string[]
  match_details: MatchEvidence[]
  validation_warnings: string[]
}

export interface Summary {
  total_source_records: number
  total_meetings: number
  merged_meetings: number
  crm_only: number
  calendar_only: number
  meetings_with_conflicts: number
  likely_duplicates: number
  meetings_with_warnings: number
}