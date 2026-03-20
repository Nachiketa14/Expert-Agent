import {
  Button,
  InlineLoading,
  Select,
  SelectItem,
  StructuredListBody,
  StructuredListCell,
  StructuredListRow,
  StructuredListWrapper,
  Tag,
  Tile,
  TextArea,
  TextInput,
} from '@carbon/react'
import { ChatLaunch, Document, Folder, NotebookReference, UserAvatar } from '@carbon/icons-react'

import {
  projectTypeLabel,
  sentenceCase,
  type ArtifactReviewFeedback,
  type ContextQueryResult,
  type DiscoverySessionDetail,
  type KnowledgeEntry,
  type NavKey,
  type RubricPayload,
  type WorkspaceResponse,
} from '../types'

type WorkspacePanelProps = {
  activeNav: NavKey
  workspace: WorkspaceResponse | null
  loadingWorkspace: boolean
  metrics: Array<{ label: string; value: string }>
  selectedSessionId: number | null
  selectedSessionDetail: DiscoverySessionDetail | null
  loadingSessionDetail: boolean
  refreshingArtifactId: number | null
  reviewingArtifactId: number | null
  savingArtifactReviewId: number | null
  contextQuery: string
  contextResults: ContextQueryResult[]
  loadingContextQuery: boolean
  generatingDecomposition: boolean
  generatingTestingPackage: boolean
  artifactReviewRubric: RubricPayload | null
  artifactReviewFeedback: Record<number, ArtifactReviewFeedback | null>
  onSelectSession: (sessionId: number) => void
  onRefreshArtifact: (artifactId: number) => void
  onReviewArtifact: (artifactId: number, reviewStatus: string) => void
  onChangeContextQuery: (value: string) => void
  onRunContextQuery: () => void
  onGenerateDecomposition: () => void
  onGenerateTestingPackage: () => void
  onSaveArtifactReview: (artifactId: number, feedback: Omit<ArtifactReviewFeedback, 'artifact_id'>) => void
}

function groupKnowledge(entries: KnowledgeEntry[]) {
  const grouped = new Map<string, KnowledgeEntry[]>()
  for (const entry of entries) {
    const items = grouped.get(entry.entry_type) ?? []
    items.push(entry)
    grouped.set(entry.entry_type, items)
  }
  return Array.from(grouped.entries())
}

function reviewTagType(status?: string) {
  if (status === 'confirmed') return 'green'
  if (status === 'conflicting') return 'red'
  if (status === 'needs_review') return 'warm-gray'
  return 'cool-gray'
}

function artifactStatusTagType(status?: string) {
  if (status === 'current') return 'green'
  if (status === 'refreshing') return 'blue'
  return 'warm-gray'
}

export function WorkspacePanel({
  activeNav,
  workspace,
  loadingWorkspace,
  metrics,
  selectedSessionId,
  selectedSessionDetail,
  loadingSessionDetail,
  refreshingArtifactId,
  reviewingArtifactId,
  savingArtifactReviewId,
  contextQuery,
  contextResults,
  loadingContextQuery,
  generatingDecomposition,
  generatingTestingPackage,
  artifactReviewRubric,
  artifactReviewFeedback,
  onSelectSession,
  onRefreshArtifact,
  onReviewArtifact,
  onChangeContextQuery,
  onRunContextQuery,
  onGenerateDecomposition,
  onGenerateTestingPackage,
  onSaveArtifactReview,
}: WorkspacePanelProps) {
  if (loadingWorkspace) {
    return (
      <Tile className="workspace-panel">
        <InlineLoading description="Loading workspace" status="active" />
      </Tile>
    )
  }

  if (!workspace) {
    return (
      <Tile className="workspace-panel">
        <p className="panel-note">The workspace could not be loaded.</p>
      </Tile>
    )
  }

  const knowledgeGroups = groupKnowledge(workspace.knowledge)

  switch (activeNav) {
    case 'overview':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Project overview</p>
              <h2>{workspace.project.name}</h2>
            </div>
            <Tag type="cool-gray">{workspace.project.default_agent}</Tag>
          </div>
          <div className="overview-grid">
            {metrics.map((metric) => (
              <div key={metric.label} className="metric-block">
                <span className="metric-label">{metric.label}</span>
                <strong>{metric.value}</strong>
              </div>
            ))}
          </div>
            <div className="text-block">
              <p className="eyebrow">Project type</p>
              <p>{projectTypeLabel(workspace.project.project_type)}</p>
            </div>
            <div className="text-block">
              <p className="eyebrow">Discovery focus</p>
              <p>{workspace.project.description}</p>
            </div>
            {workspace.project.project_type === 'change_request_discovery' && workspace.project.target_issue_id ? (
              <div className="text-block">
                <p className="eyebrow">Target Jira issue</p>
                <p>{workspace.project.target_issue_id}</p>
              </div>
            ) : null}
            <div className="text-block">
              <p className="eyebrow">Platform context</p>
              <p>{workspace.project.platform_context}</p>
            </div>
            <div className="text-block">
              <p className="eyebrow">Navigation model</p>
              <p>
                {workspace.project.project_type === 'change_request_discovery'
                  ? 'Use the same discovery system in a tighter intake mode focused on clarifying the request, capturing missing business context, and preparing structured development intake content.'
                  : 'Move between SMEs, sessions, knowledge, outputs, and source materials without forcing a rigid workflow path.'}
              </p>
            </div>
          </Tile>
      )
    case 'smes':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">SMEs</p>
              <h2>Contributor roster</h2>
            </div>
            <UserAvatar size={20} />
          </div>
          <StructuredListWrapper aria-label="SME roster">
            <StructuredListBody>
              {workspace.smes.length === 0 ? (
                <StructuredListRow>
                  <StructuredListCell>No SME profiles have been assigned to this project yet.</StructuredListCell>
                </StructuredListRow>
              ) : (
                workspace.smes.map((profile) => (
                  <StructuredListRow key={profile.id}>
                    <StructuredListCell>
                      <div className="roster-entry">
                        <strong>{profile.name}</strong>
                        <span>
                          {profile.title || sentenceCase(profile.role_mode)}
                          {profile.vertical ? ` · ${profile.vertical}` : ''}
                        </span>
                        <span>{profile.expertise || profile.whatsapp_phone}</span>
                      </div>
                    </StructuredListCell>
                  </StructuredListRow>
                ))
              )}
            </StructuredListBody>
          </StructuredListWrapper>
          <p className="panel-note">SME context shapes questioning, helps route topics, and keeps sessions grounded in the right business lens.</p>
        </Tile>
      )
    case 'sessions':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Sessions</p>
              <h2>Persistent session visibility</h2>
            </div>
            <ChatLaunch size={20} />
          </div>
          <div className="session-layout">
            <div className="session-grid">
            {workspace.sessions.map((session) => (
              <button
                key={session.id}
                type="button"
                className={`session-card session-card--selectable ${selectedSessionId === session.id ? 'is-selected' : ''}`}
                onClick={() => onSelectSession(session.id)}
              >
                <div className="session-card__header">
                  <strong>{session.title}</strong>
                  <Tag type={session.status === 'submitted' ? 'green' : session.status === 'paused' ? 'warm-gray' : 'blue'}>
                    {sentenceCase(session.status)}
                  </Tag>
                </div>
                <span>{sentenceCase(session.interaction_mode)} mode</span>
                <p>{session.summary || 'No summary yet.'}</p>
                <p className="panel-note">
                  {session.sme_name ? `${session.sme_name} · ` : ''}
                  {session.sme_role ? sentenceCase(session.sme_role) : 'Awaiting SME assignment'}
                </p>
              </button>
            ))}
          </div>
            <div className="session-detail">
              {loadingSessionDetail ? (
                <InlineLoading description="Loading session detail" status="active" />
              ) : selectedSessionDetail ? (
                <>
                  <div className="panel-heading">
                    <div>
                      <p className="eyebrow">Session detail</p>
                      <h2>{selectedSessionDetail.title}</h2>
                    </div>
                    <Tag type="cool-gray">{sentenceCase(selectedSessionDetail.channel_type ?? 'web')}</Tag>
                  </div>
                  <p className="panel-note">
                    {sentenceCase(selectedSessionDetail.interaction_mode)} · {sentenceCase(selectedSessionDetail.status)}
                    {selectedSessionDetail.topic ? ` · ${selectedSessionDetail.topic}` : ''}
                  </p>
                  <div className="session-messages">
                    {selectedSessionDetail.messages.length === 0 ? (
                      <p className="panel-note">No session messages captured yet.</p>
                    ) : (
                      selectedSessionDetail.messages.map((message, index) => (
                        <div key={`${message.role}-${index}`} className={`session-message session-message--${message.role}`}>
                          <strong>{message.role === 'assistant' ? 'Agent' : 'SME'}</strong>
                          <p>{message.content}</p>
                        </div>
                      ))
                    )}
                  </div>
                </>
              ) : (
                <p className="panel-note">Select a session to review its messages and channel detail.</p>
              )}
            </div>
          </div>
        </Tile>
      )
    case 'knowledge':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Knowledge model</p>
              <h2>Structured and conversational understanding</h2>
            </div>
            <NotebookReference size={20} />
          </div>
          <div className="knowledge-groups">
            <div className="knowledge-group">
              <p className="eyebrow">Context retrieval</p>
              <p className="panel-note">
                Query the current project context the same way a future MCP consumer would: project-scoped, structured, and tied to sessions, knowledge, artifacts, and source materials.
              </p>
              <div className="artifact-actions">
                <TextInput
                  id="context-query"
                  labelText="Context query"
                  placeholder="Find workflows, rules, constraints, or related source evidence"
                  value={contextQuery}
                  onChange={(event) => onChangeContextQuery(event.target.value)}
                />
                <Button size="sm" kind="secondary" disabled={loadingContextQuery} onClick={onRunContextQuery}>
                  {loadingContextQuery ? 'Querying…' : 'Run query'}
                </Button>
              </div>
              <div className="knowledge-list">
                {contextResults.length === 0 ? (
                  <p className="panel-note">Run a project context query to inspect what the retrieval layer would return.</p>
                ) : (
                  contextResults.map((result) => (
                    <div key={`${result.scope}-${result.item_id}-${result.title}`} className="session-card">
                      <div className="session-card__header">
                        <strong>{result.title}</strong>
                        <Tag type="cool-gray">{sentenceCase(result.scope)}</Tag>
                      </div>
                      <p>{result.snippet}</p>
                      <p className="knowledge-entry__meta">
                        {result.source_label ? `${sentenceCase(result.source_label)} · ` : ''}
                        Match score: {result.score}
                      </p>
                    </div>
                  ))
                )}
              </div>
            </div>
            {knowledgeGroups.map(([entryType, entries]) => (
              <div key={entryType} className="knowledge-group">
                <p className="eyebrow">{sentenceCase(entryType)}</p>
                <ul className="knowledge-list">
                  {entries.map((entry) => (
                    <li key={entry.id}>
                      <div className="knowledge-entry__header">
                        <strong>{entry.title}</strong>
                        <Tag type={reviewTagType(entry.review_status)}>{sentenceCase(entry.review_status ?? 'draft')}</Tag>
                      </div>
                      {entry.content ? <div>{entry.content}</div> : null}
                      {entry.source_session_title || entry.source_document_title || entry.source_sme_name || entry.provenance_note ? (
                        <div className="knowledge-entry__meta">
                          {entry.source_session_title ? `Session: ${entry.source_session_title}` : ''}
                          {entry.source_document_title ? `${entry.source_session_title ? ' · ' : ''}Source: ${entry.source_document_title}` : ''}
                          {entry.source_sme_name ? `${entry.source_session_title || entry.source_document_title ? ' · ' : ''}SME: ${entry.source_sme_name}` : ''}
                          {entry.provenance_note ? `${entry.source_session_title || entry.source_document_title || entry.source_sme_name ? ' · ' : ''}${entry.provenance_note}` : ''}
                        </div>
                      ) : null}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
          <p className="panel-note">This view should keep evolving as new sessions, transcripts, and uploaded materials add evidence to the project model.</p>
        </Tile>
      )
    case 'outputs':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Outputs</p>
              <h2>PM-controlled artifact generation</h2>
            </div>
            <Document size={20} />
          </div>
          <div className="artifact-actions">
            <Button size="sm" kind="secondary" disabled={generatingDecomposition} onClick={onGenerateDecomposition}>
              {generatingDecomposition ? 'Generating…' : 'Generate stories and acceptance criteria'}
            </Button>
            <Button size="sm" kind="secondary" disabled={generatingTestingPackage} onClick={onGenerateTestingPackage}>
              {generatingTestingPackage ? 'Generating…' : 'Generate test package'}
            </Button>
          </div>
          <div className="session-grid">
            {workspace.artifacts.map((artifact) => (
              <div key={artifact.id} className="session-card">
                <div className="session-card__header">
                  <strong>{artifact.title}</strong>
                  <Tag type="teal">{sentenceCase(artifact.artifact_type)}</Tag>
                </div>
                <div className="knowledge-entry__meta">
                  <Tag type={reviewTagType(artifact.review_status)}>{sentenceCase(artifact.review_status ?? 'draft')}</Tag>
                  <Tag type={artifactStatusTagType(artifact.generation_status)}>{sentenceCase(artifact.generation_status ?? 'stale')}</Tag>
                </div>
                <p>{artifact.content || 'This artifact is ready to be refreshed from the latest knowledge model.'}</p>
                {artifact.refresh_note ? <p className="panel-note">{artifact.refresh_note}</p> : null}
                {artifact.last_generated_at ? (
                  <p className="panel-note">Last updated: {artifact.last_generated_at}</p>
                ) : (
                  <p className="panel-note">This output has not been generated from the current knowledge model yet.</p>
                )}
                <div className="artifact-actions">
                  <Button
                    size="sm"
                    kind="primary"
                    disabled={refreshingArtifactId === artifact.id}
                    onClick={() => onRefreshArtifact(artifact.id)}
                  >
                    {refreshingArtifactId === artifact.id ? 'Refreshing…' : 'Update artifact'}
                  </Button>
                  <Button
                    size="sm"
                    kind="tertiary"
                    disabled={reviewingArtifactId === artifact.id}
                    onClick={() => onReviewArtifact(artifact.id, 'confirmed')}
                  >
                    Confirm
                  </Button>
                  <Button
                    size="sm"
                    kind="ghost"
                    disabled={reviewingArtifactId === artifact.id}
                    onClick={() => onReviewArtifact(artifact.id, 'needs_review')}
                  >
                    Needs review
                  </Button>
                </div>
                {artifactReviewRubric ? (
                  <div className="artifact-review">
                    <p className="eyebrow">Rubric review aid</p>
                    {artifactReviewRubric.artifact_guidance[artifact.artifact_type]?.length ? (
                      <ul className="knowledge-list">
                        {artifactReviewRubric.artifact_guidance[artifact.artifact_type].map((line) => (
                          <li key={line}>{line}</li>
                        ))}
                      </ul>
                    ) : (
                      <p className="panel-note">Use the shared rubric dimensions to capture structure, content, and granularity feedback.</p>
                    )}
                    <TextInput
                      id={`artifact-reviewer-${artifact.id}`}
                      labelText="Reviewer"
                      value={artifactReviewFeedback[artifact.id]?.reviewer_name ?? ''}
                      onChange={(event) =>
                        onSaveArtifactReview(artifact.id, {
                          reviewer_name: event.target.value,
                          business_clarity: artifactReviewFeedback[artifact.id]?.business_clarity ?? 0,
                          completeness: artifactReviewFeedback[artifact.id]?.completeness ?? 0,
                          granularity: artifactReviewFeedback[artifact.id]?.granularity ?? 0,
                          ambiguity: artifactReviewFeedback[artifact.id]?.ambiguity ?? 0,
                          traceability: artifactReviewFeedback[artifact.id]?.traceability ?? 0,
                          delivery_usefulness: artifactReviewFeedback[artifact.id]?.delivery_usefulness ?? 0,
                          qe_automation_readiness: artifactReviewFeedback[artifact.id]?.qe_automation_readiness ?? 0,
                          notes: artifactReviewFeedback[artifact.id]?.notes ?? '',
                        })
                      }
                    />
                    <div className="artifact-review-grid">
                      {artifactReviewRubric.dimensions.map((dimension) => (
                        <Select
                          key={`${artifact.id}-${dimension.key}`}
                          id={`${artifact.id}-${dimension.key}`}
                          labelText={dimension.label}
                          value={String((artifactReviewFeedback[artifact.id]?.[dimension.key as keyof ArtifactReviewFeedback] as number | undefined) ?? 0)}
                          onChange={(event) =>
                            onSaveArtifactReview(artifact.id, {
                              reviewer_name: artifactReviewFeedback[artifact.id]?.reviewer_name ?? '',
                              business_clarity: dimension.key === 'business_clarity' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.business_clarity ?? 0,
                              completeness: dimension.key === 'completeness' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.completeness ?? 0,
                              granularity: dimension.key === 'granularity' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.granularity ?? 0,
                              ambiguity: dimension.key === 'ambiguity' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.ambiguity ?? 0,
                              traceability: dimension.key === 'traceability' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.traceability ?? 0,
                              delivery_usefulness: dimension.key === 'delivery_usefulness' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.delivery_usefulness ?? 0,
                              qe_automation_readiness: dimension.key === 'qe_automation_readiness' ? Number(event.target.value) : artifactReviewFeedback[artifact.id]?.qe_automation_readiness ?? 0,
                              notes: artifactReviewFeedback[artifact.id]?.notes ?? '',
                            })
                          }
                        >
                          <SelectItem text="Not scored" value="0" />
                          {Object.entries(artifactReviewRubric.scale).map(([score, label]) => (
                            <SelectItem key={score} text={`${score} - ${label}`} value={score} />
                          ))}
                        </Select>
                      ))}
                    </div>
                    <TextArea
                      id={`artifact-review-notes-${artifact.id}`}
                      labelText="Review notes"
                      rows={4}
                      value={artifactReviewFeedback[artifact.id]?.notes ?? ''}
                      onChange={(event) =>
                        onSaveArtifactReview(artifact.id, {
                          reviewer_name: artifactReviewFeedback[artifact.id]?.reviewer_name ?? '',
                          business_clarity: artifactReviewFeedback[artifact.id]?.business_clarity ?? 0,
                          completeness: artifactReviewFeedback[artifact.id]?.completeness ?? 0,
                          granularity: artifactReviewFeedback[artifact.id]?.granularity ?? 0,
                          ambiguity: artifactReviewFeedback[artifact.id]?.ambiguity ?? 0,
                          traceability: artifactReviewFeedback[artifact.id]?.traceability ?? 0,
                          delivery_usefulness: artifactReviewFeedback[artifact.id]?.delivery_usefulness ?? 0,
                          qe_automation_readiness: artifactReviewFeedback[artifact.id]?.qe_automation_readiness ?? 0,
                          notes: event.target.value,
                        })
                      }
                    />
                    <p className="panel-note">
                      {savingArtifactReviewId === artifact.id ? 'Saving review feedback…' : 'Review scores and notes are saved to this artifact.'}
                    </p>
                  </div>
                ) : null}
              </div>
            ))}
          </div>
        </Tile>
      )
    case 'sources':
      return (
        <Tile className="workspace-panel">
          <div className="panel-heading">
            <div>
              <p className="eyebrow">Source materials</p>
              <h2>Shared evidence base</h2>
            </div>
            <Folder size={20} />
          </div>
          <div className="session-grid">
            {workspace.documents.map((document) => (
              <div key={document.id} className="session-card">
                <div className="session-card__header">
                  <strong>{document.title}</strong>
                  <Tag type="purple">{sentenceCase(document.source_type)}</Tag>
                </div>
                <p>{document.content}</p>
              </div>
            ))}
          </div>
        </Tile>
      )
  }
}
