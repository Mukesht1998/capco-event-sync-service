import { useEffect, useState } from 'react'

import MeetingDetails from './components/MeetingDetails'
import { getMeetings, getSummary } from './services/api'
import type { Meeting, Summary } from './types/meeting'

import './App.css'

function App() {
  const [meetings, setMeetings] = useState<Meeting[]>([])
  const [summary, setSummary] = useState<Summary | null>(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const [search, setSearch] = useState('')
  const [sourceFilter, setSourceFilter] = useState('all')
  const [conflictsOnly, setConflictsOnly] = useState(false)

  const [selectedId, setSelectedId] = useState<string | null>(
    null,
  )

  useEffect(() => {
    const controller = new AbortController()

    async function loadData() {
      try {
        const [meetingData, summaryData] = await Promise.all([
          getMeetings(controller.signal),
          getSummary(controller.signal),
        ])

        setMeetings(meetingData)
        setSummary(summaryData)

      } catch (err) {
        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : 'Unable to load meetings',
          )
        }
      } finally {
        if (!controller.signal.aborted) {
          setLoading(false)
        }
      }
    }

    void loadData()

    return () => controller.abort()
  }, [])

  const filteredMeetings = meetings.filter((meeting) => {
    const searchableText = [
      meeting.fields.title?.value,
      meeting.fields.client_name?.value,
      meeting.fields.client_company?.value,
      meeting.meeting_id,
    ]
      .join(' ')
      .toLowerCase()

    const matchesSearch = searchableText.includes(
      search.trim().toLowerCase(),
    )

    const matchesSource =
      sourceFilter === 'all' ||
      (sourceFilter === 'merged' &&
        meeting.sources.length === 2) ||
      (sourceFilter === 'crm' &&
        meeting.sources.length === 1 &&
        meeting.sources.includes('crm')) ||
      (sourceFilter === 'calendar' &&
        meeting.sources.length === 1 &&
        meeting.sources.includes('calendar'))

    const matchesConflict =
      !conflictsOnly || meeting.conflict_fields.length > 0

    return matchesSearch && matchesSource && matchesConflict
  })

  const selectedMeeting = meetings.find(
    (meeting) => meeting.meeting_id === selectedId,
  )

  if (loading) {
    return (
      <main className="container">
        Loading meetings...
      </main>
    )
  }

  if (error) {
    return (
      <main className="container">
        <h1>Event Sync Service</h1>

        <div className="warning" role="alert">
          {error}
        </div>

        <button onClick={() => window.location.reload()}>
          Retry
        </button>
      </main>
    )
  }

  const cards = summary
    ? [
        ['Source records', summary.total_source_records],
        ['Unified meetings', summary.total_meetings],
        ['Merged meetings', summary.merged_meetings],
        ['CRM only', summary.crm_only],
        ['Calendar only', summary.calendar_only],
        ['With conflicts', summary.meetings_with_conflicts],
        ['Likely duplicates', summary.likely_duplicates],
        ['Data quality warnings', summary.meetings_with_warnings],
      ]
    : []

  return (
    <main className="container">

      <header className="page-header">
        <h1>Event Sync Service</h1>

        <p>
          CRM and Calendar meeting reconciliation dashboard
        </p>
      </header>

      <section className="stats-grid">
        {cards.map(([label, value]) => (
          <article className="stat-card" key={label}>
            <p>{label}</p>
            <strong>{value}</strong>
          </article>
        ))}
      </section>

      <section className="panel">

        <div className="section-heading">
          <h2>Unified meetings</h2>

          <span>
            Showing {filteredMeetings.length} of {meetings.length}
          </span>
        </div>

        <div className="filters">

          <input
            type="search"
            placeholder="Search meetings or clients..."
            aria-label="Search meetings"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />

          <select
            aria-label="Filter by source"
            value={sourceFilter}
            onChange={(event) =>
              setSourceFilter(event.target.value)
            }
          >
            <option value="all">All sources</option>
            <option value="merged">Merged meetings</option>
            <option value="crm">CRM only</option>
            <option value="calendar">Calendar only</option>
          </select>

          <label className="checkbox-label">
            <input
              type="checkbox"
              checked={conflictsOnly}
              onChange={(event) =>
                setConflictsOnly(event.target.checked)
              }
            />

            Conflicts only
          </label>

        </div>

        <div className="table-wrapper">
          <table>

            <thead>
              <tr>
                <th>Meeting</th>
                <th>Client</th>
                <th>Start date / time</th>
                <th>Status</th>
                <th>Sources</th>
                <th>Conflicts</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>

              {filteredMeetings.map((meeting) => (
                <tr key={meeting.meeting_id}>

                  <td>
                    <strong>
                      {meeting.fields.title?.value || 'Untitled'}
                    </strong>

                    {meeting.duplicate_candidates.length > 0 && (
                      <small>Likely duplicate detected</small>
                    )}

                    {meeting.validation_warnings.length > 0 && (
                      <small>Data quality warning</small>
                    )}
                  </td>

                  <td>
                    {meeting.fields.client_name?.value || '—'}
                  </td>

                  <td>
                    {String(
                      meeting.fields.start_at?.value ||
                        meeting.fields.meeting_date?.value ||
                        'Unknown',
                    ).replace('T', ' ')}
                  </td>

                  <td>
                    {meeting.fields.status?.value || 'Unknown'}
                  </td>

                  <td>
                    {meeting.sources.map((source) => (
                      <span
                        key={source}
                        className={`badge ${source}`}
                      >
                        {source.toUpperCase()}
                      </span>
                    ))}
                  </td>

                  <td>
                    {meeting.conflict_fields.length > 0 ? (
                      <span className="badge conflict">
                        {meeting.conflict_fields.length}
                      </span>
                    ) : (
                      'None'
                    )}
                  </td>

                  <td>
                    <button
                      onClick={() =>
                        setSelectedId(meeting.meeting_id)
                      }
                    >
                      View details
                    </button>
                  </td>

                </tr>
              ))}

              {filteredMeetings.length === 0 && (
                <tr>
                  <td colSpan={7}>
                    No matching meetings found.
                  </td>
                </tr>
              )}

            </tbody>
          </table>
        </div>

      </section>

      {selectedMeeting && (
        <MeetingDetails
          key={selectedMeeting.meeting_id}
          meeting={selectedMeeting}
          onClose={() => setSelectedId(null)}
        />
      )}

      <footer>
        Event Sync Service · CRM and Calendar reconciliation
      </footer>

    </main>
  )
}

export default App