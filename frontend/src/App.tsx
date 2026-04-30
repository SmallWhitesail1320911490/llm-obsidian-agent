import { FormEvent, ReactNode, useEffect, useMemo, useState } from 'react';
import {
  BookOpen,
  ChevronDown,
  ChevronRight,
  CheckCircle2,
  CircleAlert,
  ClipboardCheck,
  Loader2,
  Map as MapIcon,
  MessageSquarePlus,
  RefreshCw,
  Send,
  Settings2,
  Trash2,
} from 'lucide-react';

import {
  api,
  ChatStreamMeta,
  KnowledgeArticle,
  Message,
  OrganizeJobSummary,
  SessionDetail,
  SessionSummary,
  SettingsStatus,
  SettingsUpdate,
} from './api';
import './styles.css';

type DraftMessage = Pick<Message, 'role' | 'content'> & { id: number | string };
type MainView = 'chat' | 'map';
type SidebarSectionKey = 'settings' | 'review' | 'knowledge';

type MindMapNode = {
  name: string;
  children: MindMapNode[];
  article?: KnowledgeArticle;
};

function App() {
  const [settings, setSettings] = useState<SettingsStatus | null>(null);
  const [settingsDraft, setSettingsDraft] = useState<SettingsUpdate | null>(null);
  const [sessions, setSessions] = useState<SessionSummary[]>([]);
  const [jobs, setJobs] = useState<OrganizeJobSummary[]>([]);
  const [articles, setArticles] = useState<KnowledgeArticle[]>([]);
  const [activeSession, setActiveSession] = useState<SessionDetail | null>(null);
  const [messages, setMessages] = useState<DraftMessage[]>([]);
  const [message, setMessage] = useState('');
  const [activeView, setActiveView] = useState<MainView>('chat');
  const [expandedSections, setExpandedSections] = useState<Record<SidebarSectionKey, boolean>>({
    settings: false,
    review: true,
    knowledge: false,
  });
  const [isSending, setIsSending] = useState(false);
  const [isUpdatingJob, setIsUpdatingJob] = useState(false);
  const [isSavingSettings, setIsSavingSettings] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    void refreshWorkspace();
  }, []);

  const statusTone = useMemo(() => {
    if (!settings) return 'muted';
    if (settings.ark_configured && settings.obsidian_configured) return 'ready';
    return 'warn';
  }, [settings]);

  const reviewJobs = jobs.filter(isReviewableJob);
  const pendingReviewCount = reviewJobs.length;
  const healthyArticleCount = articles.filter((article) => article.exists).length;

  async function refreshWorkspace() {
    try {
      const [nextSettings, nextSessions, nextJobs, nextArticles] = await Promise.all([
        api.getSettings(),
        api.listSessions(),
        api.listJobs(),
        api.listKnowledgeArticles(),
      ]);
      setSettings(nextSettings);
      setSettingsDraft(draftFromSettings(nextSettings));
      setSessions(nextSessions);
      setJobs(nextJobs);
      setArticles(nextArticles);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : '工作台连接失败');
    }
  }

  async function openSession(id: number) {
    try {
      const detail = await api.getSession(id);
      setActiveSession(detail);
      setMessages(detail.messages);
      setActiveView('chat');
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : '会话读取失败');
    }
  }

  async function deleteSession(id: number, title: string) {
    const confirmed = window.confirm('删除这个会话？聊天记录会从本地历史中移除，已写入 Obsidian 的知识笔记不会删除。');
    if (!confirmed) return;

    try {
      await api.deleteSession(id);
      const [nextSessions, nextJobs] = await Promise.all([api.listSessions(), api.listJobs()]);
      setSessions(nextSessions);
      setJobs(nextJobs);
      if (activeSession?.id === id) {
        setActiveSession(null);
        setMessages([]);
        setMessage('');
      }
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : `删除会话“${title}”失败`);
    }
  }

  function startNewSession() {
    setActiveSession(null);
    setMessages([]);
    setMessage('');
    setActiveView('chat');
  }

  async function submitMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const trimmed = message.trim();
    if (!trimmed || isSending) return;

    const optimisticUser: DraftMessage = { id: `user-${Date.now()}`, role: 'user', content: trimmed };
    const assistantDraftId = `assistant-${Date.now()}`;
    const optimisticAssistant: DraftMessage = { id: assistantDraftId, role: 'assistant', content: '' };
    setMessages((current) => [...current, optimisticUser, optimisticAssistant]);
    setMessage('');
    setIsSending(true);
    setError(null);

    try {
      const streamedMeta: { current?: ChatStreamMeta } = {};
      await api.streamChat(trimmed, activeSession?.id ?? null, {
        onDelta: (content) => {
          setMessages((current) =>
            current.map((item) =>
              item.id === assistantDraftId ? { ...item, content: item.content + content } : item,
            ),
          );
        },
        onMeta: (meta) => {
          streamedMeta.current = meta;
        },
      });
      if (!streamedMeta.current) {
        throw new Error('流式请求没有返回会话信息');
      }
      const detail = await api.getSession(streamedMeta.current.session_id);
      const [nextSessions, nextJobs, nextArticles] = await Promise.all([
        api.listSessions(),
        api.listJobs(),
        api.listKnowledgeArticles(),
      ]);
      setActiveSession(detail);
      setMessages(detail.messages);
      setSessions(nextSessions);
      setJobs(nextJobs);
      setArticles(nextArticles);
    } catch (err) {
      setError(err instanceof Error ? err.message : '发送失败');
      setMessages((current) => current.filter((item) => item.id !== optimisticUser.id && item.id !== assistantDraftId));
    } finally {
      setIsSending(false);
    }
  }

  async function saveJob(jobId: number) {
    if (isUpdatingJob) return;
    setIsUpdatingJob(true);
    setError(null);
    try {
      await api.saveJob(jobId);
      const [nextJobs, nextArticles] = await Promise.all([api.listJobs(), api.listKnowledgeArticles()]);
      setJobs(nextJobs);
      setArticles(nextArticles);
    } catch (err) {
      setError(err instanceof Error ? err.message : '手动沉淀失败');
    } finally {
      setIsUpdatingJob(false);
    }
  }

  async function skipJob(jobId: number) {
    if (isUpdatingJob) return;
    setIsUpdatingJob(true);
    setError(null);
    try {
      await api.skipJob(jobId);
      setJobs(await api.listJobs());
    } catch (err) {
      setError(err instanceof Error ? err.message : '跳过沉淀失败');
    } finally {
      setIsUpdatingJob(false);
    }
  }

  async function submitSettings(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!settingsDraft || isSavingSettings) return;

    setIsSavingSettings(true);
    setError(null);
    try {
      const payload: SettingsUpdate = {
        ark_base_url: settingsDraft.ark_base_url.trim(),
        ark_model: settingsDraft.ark_model.trim(),
        obsidian_vault_path: settingsDraft.obsidian_vault_path.trim(),
        managed_folder: settingsDraft.managed_folder.trim() || 'LLM学习体系',
        chat_history_limit: Number(settingsDraft.chat_history_limit),
      };
      const key = settingsDraft.ark_api_key?.trim();
      if (key) {
        payload.ark_api_key = key;
      }
      const nextSettings = await api.updateSettings(payload);
      setSettings(nextSettings);
      setSettingsDraft(draftFromSettings(nextSettings));
    } catch (err) {
      setError(err instanceof Error ? err.message : '配置保存失败');
    } finally {
      setIsSavingSettings(false);
    }
  }

  function toggleSidebarSection(section: SidebarSectionKey) {
    setExpandedSections((current) => ({ ...current, [section]: !current[section] }));
  }

  return (
    <main className="workspace">
      <aside className="sidebar" aria-label="会话">
        <div className="brand-block">
          <div className="brand-mark">
            <BookOpen size={22} aria-hidden="true" />
          </div>
          <div>
            <h1>LLM Obsidian Agent</h1>
            <p>本地学习工作台</p>
          </div>
        </div>

        <div className="sidebar-actions">
          <button className="primary-button" type="button" onClick={startNewSession}>
            <MessageSquarePlus size={18} aria-hidden="true" />
            <span>新会话</span>
          </button>
          <button className="icon-button" type="button" onClick={refreshWorkspace} aria-label="刷新">
            <RefreshCw size={18} aria-hidden="true" />
          </button>
        </div>

        <div className="session-list">
          {sessions.length === 0 ? (
            <div className="empty-state">暂无历史会话</div>
          ) : (
            sessions.map((session) => (
              <div
                className={session.id === activeSession?.id ? 'session-item active' : 'session-item'}
                key={session.id}
              >
                <button className="session-open" type="button" onClick={() => void openSession(session.id)}>
                  <span>{session.title}</span>
                  <time>{new Date(session.updated_at).toLocaleString()}</time>
                </button>
                <button
                  className="session-delete"
                  type="button"
                  aria-label={`删除会话：${session.title}`}
                  onClick={() => void deleteSession(session.id, session.title)}
                >
                  <Trash2 size={15} aria-hidden="true" />
                </button>
              </div>
            ))
          )}
        </div>
      </aside>

      <section className={activeView === 'map' ? 'chat-panel map-mode' : 'chat-panel'} aria-label="主页">
        <header className="chat-header">
          <div>
            <p className="eyebrow">{activeView === 'map' ? '知识地图' : '当前会话'}</p>
            <h2>{activeView === 'map' ? '学习体系思维导图' : activeSession?.title ?? '新的学习问题'}</h2>
          </div>
          <div className="header-actions">
            <div className="view-switch" aria-label="主页视图">
              <button
                className={activeView === 'chat' ? 'active' : ''}
                type="button"
                aria-pressed={activeView === 'chat'}
                onClick={() => setActiveView('chat')}
              >
                聊天
              </button>
              <button
                className={activeView === 'map' ? 'active' : ''}
                type="button"
                aria-pressed={activeView === 'map'}
                onClick={() => setActiveView('map')}
              >
                思维导图
              </button>
            </div>
            <div className={`system-pill ${statusTone}`}>
              {statusTone === 'ready' ? <CheckCircle2 size={17} aria-hidden="true" /> : <CircleAlert size={17} aria-hidden="true" />}
              <span>{statusTone === 'ready' ? '配置就绪' : '等待配置'}</span>
            </div>
          </div>
        </header>

        {activeView === 'chat' ? (
          <div className="message-stream">
            {messages.length === 0 ? (
              <div className="welcome-block">
                <div className="welcome-watermark" aria-hidden="true">
                  <BookOpen size={118} strokeWidth={1.15} />
                </div>
                <h3>把问题问清楚，值得复习的知识会进库</h3>
                <p>系统会跳过问候、测试和无学习价值的短回复；上下文模糊但可能有用的内容会先等待你确认。</p>
              </div>
            ) : (
              messages.map((item) => (
                <article className={`message ${item.role}`} key={item.id}>
                  <div className="message-role">{item.role === 'user' ? '你' : '助手'}</div>
                  <MessageContent message={item} />
                </article>
              ))
            )}
          </div>
        ) : (
          <KnowledgeMindMap articles={articles} rootName={settings?.managed_folder ?? 'LLM学习体系'} />
        )}

        {error ? <div className="error-strip">{error}</div> : null}

        {activeView === 'chat' ? (
          <form className="composer" onSubmit={(event) => void submitMessage(event)}>
            <textarea
              value={message}
              onChange={(event) => setMessage(event.target.value)}
              placeholder="输入一个学习问题..."
              rows={3}
            />
            <button className="send-button" type="submit" disabled={!message.trim() || isSending}>
              {isSending ? <Loader2 className="spin" size={18} aria-hidden="true" /> : <Send size={18} aria-hidden="true" />}
              <span>{isSending ? '发送中' : '发送'}</span>
            </button>
          </form>
        ) : null}
      </section>

      <aside className="status-panel" aria-label="状态">
        <section className="status-section">
          <h2>Ark</h2>
          <dl>
            <div>
              <dt>模型</dt>
              <dd>{settings?.ark_model ?? '读取中'}</dd>
            </div>
            <div>
              <dt>接口</dt>
              <dd>{settings?.ark_configured ? '已配置' : '未配置'}</dd>
            </div>
          </dl>
        </section>

        <section className="status-section">
          <h2>Obsidian</h2>
          <dl>
            <div>
              <dt>Vault</dt>
              <dd>{settings?.obsidian_vault_path ?? '读取中'}</dd>
            </div>
            <div>
              <dt>写入</dt>
              <dd>{settings?.obsidian_configured ? '可用' : '路径不可用'}</dd>
            </div>
          </dl>
        </section>

        <CollapsibleSection
          badge={statusTone === 'ready' ? '就绪' : '待完善'}
          badgeTone={statusTone}
          expanded={expandedSections.settings}
          icon={<Settings2 size={16} aria-hidden="true" />}
          onToggle={() => toggleSidebarSection('settings')}
          title="配置向导"
        >
          {settingsDraft ? (
            <form className="settings-form" onSubmit={(event) => void submitSettings(event)}>
              <label className="settings-field" htmlFor="arkBaseUrl">
                <span>接口地址</span>
                <input
                  id="arkBaseUrl"
                  value={settingsDraft.ark_base_url}
                  onChange={(event) => setSettingsDraft({ ...settingsDraft, ark_base_url: event.target.value })}
                />
              </label>
              <label className="settings-field" htmlFor="arkModel">
                <span>模型</span>
                <input
                  id="arkModel"
                  value={settingsDraft.ark_model}
                  onChange={(event) => setSettingsDraft({ ...settingsDraft, ark_model: event.target.value })}
                />
              </label>
              <label className="settings-field" htmlFor="arkApiKey">
                <span>API Key</span>
                <input
                  id="arkApiKey"
                  type="password"
                  value={settingsDraft.ark_api_key ?? ''}
                  placeholder="留空表示不修改当前密钥"
                  onChange={(event) => setSettingsDraft({ ...settingsDraft, ark_api_key: event.target.value })}
                />
              </label>
              <label className="settings-field" htmlFor="obsidianVault">
                <span>Vault</span>
                <input
                  id="obsidianVault"
                  value={settingsDraft.obsidian_vault_path}
                  onChange={(event) => setSettingsDraft({ ...settingsDraft, obsidian_vault_path: event.target.value })}
                />
              </label>
              <div className="settings-grid">
                <label className="settings-field" htmlFor="managedFolder">
                  <span>管理目录</span>
                  <input
                    id="managedFolder"
                    value={settingsDraft.managed_folder}
                    onChange={(event) => setSettingsDraft({ ...settingsDraft, managed_folder: event.target.value })}
                  />
                </label>
                <label className="settings-field" htmlFor="chatHistoryLimit">
                  <span>历史窗口</span>
                  <input
                    id="chatHistoryLimit"
                    min={1}
                    max={100}
                    type="number"
                    value={settingsDraft.chat_history_limit}
                    onChange={(event) =>
                      setSettingsDraft({
                        ...settingsDraft,
                        chat_history_limit: Math.max(1, Number(event.target.value) || 1),
                      })
                    }
                  />
                </label>
              </div>
              <button className="wide-button" type="submit" disabled={isSavingSettings}>
                {isSavingSettings ? '保存中' : '保存配置'}
              </button>
            </form>
          ) : (
            <p className="panel-note">正在读取配置</p>
          )}
        </CollapsibleSection>

        <CollapsibleSection
          badge={`${reviewJobs.length} 条`}
          expanded={expandedSections.review}
          icon={<ClipboardCheck size={16} aria-hidden="true" />}
          onToggle={() => toggleSidebarSection('review')}
          title="沉淀审核"
        >
          <div className="review-list">
            {reviewJobs.length === 0 ? (
              <p className="panel-note">暂无待审核内容</p>
            ) : (
              reviewJobs.map((job) => (
                <article className={`review-item ${job.status}`} key={job.id}>
                  <div>
                    <strong>{job.session_title}</strong>
                    <span>{jobStatusText(job)}</span>
                  </div>
                  <p>{job.user_preview || job.decision_reason || '没有预览内容'}</p>
                  <small>{job.article_path ?? job.decision_reason}</small>
                  {job.status === 'candidate' || job.status === 'skipped' ? (
                    <div className="inline-actions">
                      <button type="button" onClick={() => void saveJob(job.id)} disabled={isUpdatingJob}>
                        沉淀
                      </button>
                      {job.status === 'candidate' ? (
                        <button type="button" onClick={() => void skipJob(job.id)} disabled={isUpdatingJob}>
                          跳过
                        </button>
                      ) : null}
                    </div>
                  ) : null}
                </article>
              ))
            )}
          </div>
        </CollapsibleSection>

        <CollapsibleSection
          badge={`${healthyArticleCount} 篇`}
          expanded={expandedSections.knowledge}
          icon={<MapIcon size={16} aria-hidden="true" />}
          last
          onToggle={() => toggleSidebarSection('knowledge')}
          title="知识地图"
        >
          <div className="article-list">
            {articles.length === 0 ? (
              <p className="panel-note">暂无知识文章</p>
            ) : (
              articles.map((article) => (
                <article className="article-item" key={article.id}>
                  <div>
                    <strong>{article.topic}</strong>
                    <span className={article.exists ? 'article-ready' : 'article-missing'}>
                      {article.exists ? '已同步' : '文件缺失'}
                    </span>
                  </div>
                  <p>{article.path}</p>
                  <small>{article.size > 0 ? `${Math.ceil(article.size / 1024)} KB` : '等待写入'}</small>
                </article>
              ))
            )}
          </div>
        </CollapsibleSection>
      </aside>
    </main>
  );
}

function CollapsibleSection({
  badge,
  badgeTone,
  children,
  expanded,
  icon,
  last,
  onToggle,
  title,
}: {
  badge: string;
  badgeTone?: string;
  children: ReactNode;
  expanded: boolean;
  icon?: ReactNode;
  last?: boolean;
  onToggle: () => void;
  title: string;
}) {
  const contentId = `sidebar-section-${title}`;

  return (
    <section className={last ? 'status-section last' : 'status-section'}>
      <button
        className="collapsible-trigger"
        type="button"
        aria-expanded={expanded}
        aria-controls={contentId}
        onClick={onToggle}
      >
        <span className="collapsible-title">
          {icon}
          <span>{title}</span>
        </span>
        <span className="collapsible-meta">
          <span className={badgeTone ? `metric-chip ${badgeTone}` : 'metric-chip'}>{badge}</span>
          {expanded ? <ChevronDown size={16} aria-hidden="true" /> : <ChevronRight size={16} aria-hidden="true" />}
        </span>
      </button>
      {expanded ? (
        <div className="collapsible-content" id={contentId}>
          {children}
        </div>
      ) : null}
    </section>
  );
}

function KnowledgeMindMap({ articles, rootName }: { articles: KnowledgeArticle[]; rootName: string }) {
  const tree = buildKnowledgeTree(articles, rootName);

  return (
    <section className="mind-map-view" role="region" aria-label="知识思维导图">
      {articles.length === 0 ? (
        <div className="mind-map-empty">
          <MapIcon size={28} aria-hidden="true" />
          <h3>还没有可视化的知识节点</h3>
          <p>当有内容写入 Obsidian 后，这里会按主题自动长出分支。</p>
        </div>
      ) : (
        <div className="mind-map-canvas">
          <MindMapNodeView node={tree} depth={0} />
        </div>
      )}
    </section>
  );
}

function MindMapNodeView({ node, depth }: { node: MindMapNode; depth: number }) {
  const childCount = node.children.length;
  const status = node.article ? (node.article.exists ? '已同步' : '文件缺失') : `${childCount} 个分支`;

  return (
    <div className={`mind-branch depth-${Math.min(depth, 3)}`}>
      <div className={node.article?.exists === false ? 'mind-node missing' : 'mind-node'}>
        <strong>{node.name}</strong>
        <span>{status}</span>
      </div>
      {node.children.length > 0 ? (
        <div className="mind-children">
          {node.children.map((child) => (
            <MindMapNodeView node={child} depth={depth + 1} key={`${depth}-${child.name}`} />
          ))}
        </div>
      ) : null}
    </div>
  );
}

function buildKnowledgeTree(articles: KnowledgeArticle[], rootName: string): MindMapNode {
  const root: MindMapNode = { name: rootName, children: [] };

  articles.forEach((article) => {
    const parts = article.topic
      .split('/')
      .map((part) => part.trim())
      .filter(Boolean);
    let cursor = root;
    parts.forEach((part, index) => {
      let child = cursor.children.find((item) => item.name === part);
      if (!child) {
        child = { name: part, children: [] };
        cursor.children.push(child);
      }
      if (index === parts.length - 1) {
        child.article = article;
      }
      cursor = child;
    });
  });

  sortMindMapTree(root);
  return root;
}

function sortMindMapTree(node: MindMapNode) {
  node.children.sort((left, right) => left.name.localeCompare(right.name, 'zh-Hans-CN'));
  node.children.forEach(sortMindMapTree);
}

function draftFromSettings(settings: SettingsStatus): SettingsUpdate {
  return {
    ark_api_key: '',
    ark_base_url: settings.ark_base_url,
    ark_model: settings.ark_model,
    obsidian_vault_path: settings.obsidian_vault_path,
    managed_folder: settings.managed_folder,
    chat_history_limit: settings.chat_history_limit,
  };
}

function isReviewableJob(job: OrganizeJobSummary): boolean {
  return job.status === 'candidate' && !job.decision_reason.includes('内容价值不明确');
}

function jobStatusText(job: OrganizeJobSummary): string {
  if (job.status === 'pending') return '等待整理';
  if (job.status === 'running') return '正在整理';
  if (job.status === 'success') return '已写入 Obsidian';
  if (job.status === 'skipped') return '已跳过';
  if (job.status === 'candidate') return '待确认';
  return '整理失败';
}

function MessageContent({ message }: { message: DraftMessage }) {
  if (message.role !== 'assistant') {
    return <p className="message-content">{message.content}</p>;
  }

  return <div className="message-content">{renderAssistantContent(message.content)}</div>;
}

function renderAssistantContent(content: string): ReactNode[] {
  const nodes: ReactNode[] = [];
  const paragraph: string[] = [];
  let listItems: string[] = [];
  let listKind: 'ul' | 'ol' = 'ul';

  const flushParagraph = () => {
    if (paragraph.length === 0) return;
    const text = paragraph.join(' ').trim();
    if (text) {
      nodes.push(<p key={`p-${nodes.length}`}>{renderInline(text, `p-${nodes.length}`)}</p>);
    }
    paragraph.length = 0;
  };

  const flushList = () => {
    if (listItems.length === 0) return;
    const Tag = listKind;
    nodes.push(
      <Tag key={`list-${nodes.length}`}>
        {listItems.map((item, index) => (
          <li key={`${nodes.length}-${index}`}>{renderInline(item, `${nodes.length}-${index}`)}</li>
        ))}
      </Tag>,
    );
    listItems = [];
  };

  content.split('\n').forEach((rawLine) => {
    const line = rawLine.trimEnd();
    const trimmed = line.trim();

    if (!trimmed) {
      flushParagraph();
      flushList();
      return;
    }

    const heading = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (heading) {
      flushParagraph();
      flushList();
      const level = Math.min(heading[1].length, 4);
      nodes.push(
        <div className={`message-heading level-${level}`} key={`h-${nodes.length}`}>
          {renderInline(heading[2], `h-${nodes.length}`)}
        </div>,
      );
      return;
    }

    const bullet = trimmed.match(/^[-*]\s+(.+)$/);
    const ordered = trimmed.match(/^\d+[.、]\s+(.+)$/);
    if (bullet || ordered) {
      flushParagraph();
      const nextKind = ordered ? 'ol' : 'ul';
      if (listItems.length > 0 && listKind !== nextKind) {
        flushList();
      }
      listKind = nextKind;
      listItems.push((bullet?.[1] ?? ordered?.[1] ?? '').trim());
      return;
    }

    flushList();
    paragraph.push(trimmed);
  });

  flushParagraph();
  flushList();
  return nodes.length > 0 ? nodes : [<p key="empty">{content}</p>];
}

function renderInline(text: string, keyPrefix: string): ReactNode[] {
  const pieces = text.split(/(\*\*[^*]+\*\*)/g).filter(Boolean);
  return pieces.map((piece, index) => {
    if (piece.startsWith('**') && piece.endsWith('**')) {
      return <strong key={`${keyPrefix}-strong-${index}`}>{piece.slice(2, -2)}</strong>;
    }
    return <span key={`${keyPrefix}-text-${index}`}>{piece}</span>;
  });
}

export default App;
