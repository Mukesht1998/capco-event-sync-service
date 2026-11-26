import { useEffect, useRef } from 'react'
import type { FieldValue, Meeting } from '../types/meeting'

interface Props {
  meeting: Meeting
  onClose: () => void
}

function formatValue(value: FieldValue): string {
  if (Array.isArray(value)) {
    return value.join(', ') || 'None'
  }

  if (typeof value === 'boolean') {
    return value ? 'Yes' : 'No'
  }

  return value
}

export default function MeetingDetails({
  meeting,
  onClose,
}: Props) {
  const dialogRef = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    const dialog = dialogRef.current

    if (dialog && !dialog.open) {
      dialog.showModal()
    }

    const previousOverflow = document.body.style.overflow
    document.body.style.overflow = 'hidden'

    return () => {
      dialog?.close()
      document.body.style.overflow = previousOverflow
    }
  }, [])

  return (
    <dialog
      ref={dialogRef}
      className="meeting-drawer"
      aria-labelledby="drawer-title"
      onCancel={(event) => {
        event.preventDefault()
        onClose()
      }}
    >
      <div className="drawer-header">
        <div>
          <small>Meeting details</small>

          <h2 id="drawer-title">
            {meeting.fields.title?.value || 'Untitled meeting'}
          </h2>

          <p>{meeting.meeting_id}</p>
        </div>

        <button
          className="close-button"
          aria-label="Close meeting details"
          onClick={onClose}
        >
          ×
        </button>
      </div>

      <div className="drawer-content">

        <div className="drawer-summary">

          {meeting.sources.map((source) => (
            <span
              key={source}
              className={`badge ${source}`}
            >
              {source.toUpperCase()}
            </span>
          ))}

          {meeting.conflict_fields.length > 0 && (
            <span className="badge conflict">
              {meeting.conflict_fields.length} conflicting fields
            </span>
          )}

          {meeting.conflict_fields.length === 0 && (
            <span className="badge neutral">
              No conflicts
            </span>
          )}

        </div>

        {meeting.duplicate_candidates.length > 0 && (
          <div className="warning">
            <strong>Likely duplicate records</strong>

            <p>
              {meeting.duplicate_candidates.join(', ')}
            </p>
          </div>
        )}

        {meeting.validation_warnings.length > 0 && (
          <div className="warning">
            <strong>Data quality warnings</strong>

            {meeting.validation_warnings.map((warning, index) => (
              <p key={index}>{warning}</p>
            ))}
          </div>
        )}

        <h3>Field-level provenance</h3>

        <p className="section-description">
          Selected values, original sources and conflicting alternatives.
        </p>

        <div className="table-wrapper">
          <table className="provenance-table">

            <thead>
              <tr>
                <th>Field</th>
                <th>Selected value</th>
                <th>Source</th>
                <th>Other source values</th>
                <th>Conflict</th>
              </tr>
            </thead>

            <tbody>
              {Object.entries(meeting.fields).map(
                ([name, field]) => (
                  <tr
                    key={name}
                    className={
                      field.conflict ? 'conflict-row' : ''
                    }
                  >
                    <td className="field-name">
                      {name.replaceAll('_', ' ')}
                    </td>

                    <td>{formatValue(field.value)}</td>

                    <td>
                      <span className={`badge ${field.source}`}>
                        {field.source.toUpperCase()}
                      </span>

                      <small>{field.source_id}</small>
                    </td>

                    <td>
                      {field.alternatives.map(
                        (alternative, index) => (
                          <div
                            key={index}
                            className="alternative"
                          >
                            <strong>
                              {alternative.source_id}
                            </strong>

                            <p>
                              {formatValue(alternative.value)}
                            </p>
                          </div>
                        ),
                      )}

                      {field.alternatives.length === 0 && '—'}

                      {field.note && (
                        <small>{field.note}</small>
                      )}
                    </td>

                    <td>
                      {field.conflict ? (
                        <span className="badge conflict">
                          Conflict
                        </span>
                      ) : (
                        'No'
                      )}
                    </td>
                  </tr>
                ),
              )}
            </tbody>

          </table>
        </div>

        <h3>Matching evidence</h3>

        {meeting.match_details.length === 0 && (
          <p className="section-description">
            No cross-source match.
          </p>
        )}

        {meeting.match_details.map((match) => (
          <div
            key={match.calendar_id}
            className="evidence"
          >
            <strong>
              {match.crm_id} ↔ {match.calendar_id}
            </strong>

            <p>
              Heuristic match score: {match.score}/12
            </p>

            <ul>
              {match.reasons.map((reason, index) => (
                <li key={index}>{reason}</li>
              ))}
            </ul>
          </div>
        ))}

        <h3>Original source records</h3>

        <p className="section-description">
          Original input records preserved for transparency
          and traceability.
        </p>

        {meeting.source_records.map((record) => (
          <details
            key={`${record.source}-${record.source_id}`}
          >
            <summary>
              {record.source.toUpperCase()} — {record.source_id}
            </summary>

            <pre>
              {JSON.stringify(record.raw_data, null, 2)}
            </pre>
          </details>
        ))}

      </div>
    </dialog>
  )
}