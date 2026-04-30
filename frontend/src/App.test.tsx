import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';

import App from './App';
import { api } from './api';

vi.mock('./api', () => ({
  api: {
    getSettings: vi.fn(() =>
      Promise.resolve({
        ark_configured: true,
        obsidian_configured: true,
        obsidian_vault_path: 'D:\\Documents\\Obsidian Vault',
        ark_model: 'ark-code-latest',
        ark_base_url: 'https://ark.cn-beijing.volces.com/api/coding/v3',
        managed_folder: 'LLM学习体系',
        chat_history_limit: 12,
      }),
    ),
    updateSettings: vi.fn(),
    listSessions: vi.fn(() => Promise.resolve([])),
    listJobs: vi.fn(() => Promise.resolve([])),
    listKnowledgeArticles: vi.fn(() => Promise.resolve([])),
    getSession: vi.fn(),
    getJob: vi.fn(),
    saveJob: vi.fn(),
    skipJob: vi.fn(),
    deleteSession: vi.fn(),
    chat: vi.fn(),
  },
}));

describe('App', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders the local learning workspace shell', async () => {
    render(<App />);

    expect(screen.getByRole('heading', { name: 'LLM Obsidian Agent' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: '新会话' })).toBeInTheDocument();
    expect(screen.getByPlaceholderText('输入一个学习问题...')).toBeInTheDocument();
    expect(screen.getByText('Ark')).toBeInTheDocument();
    expect(screen.getByText('Obsidian')).toBeInTheDocument();
    expect(screen.queryByText('智能沉淀')).not.toBeInTheDocument();
    expect(screen.getByText('知识地图')).toBeInTheDocument();
    expect(screen.getByText('配置向导')).toBeInTheDocument();
    expect(await screen.findByText('ark-code-latest')).toBeInTheDocument();
  });

  it('deletes an old session after confirmation', async () => {
    vi.mocked(api.listSessions)
      .mockResolvedValueOnce([
        { id: 7, title: '旧会话', created_at: '2026-04-28T00:00:00Z', updated_at: '2026-04-28T00:00:00Z' },
      ])
      .mockResolvedValueOnce([]);
    vi.mocked(api.deleteSession).mockResolvedValue(undefined);
    const confirm = vi.spyOn(window, 'confirm').mockReturnValue(true);
    render(<App />);

    const deleteButton = await screen.findByRole('button', { name: '删除会话：旧会话' });
    fireEvent.click(deleteButton);

    await waitFor(() => expect(api.deleteSession).toHaveBeenCalledWith(7));
    expect(confirm).toHaveBeenCalledWith('删除这个会话？聊天记录会从本地历史中移除，已写入 Obsidian 的知识笔记不会删除。');
    await waitFor(() => expect(screen.queryByText('旧会话')).not.toBeInTheDocument());
    confirm.mockRestore();
  });

  it('renders product panels and saves settings', async () => {
    vi.mocked(api.listJobs).mockResolvedValue([
      {
        id: 3,
        session_id: 2,
        user_message_id: 4,
        assistant_message_id: 5,
        status: 'candidate',
        article_path: null,
        error: null,
        decision: 'candidate',
        decision_reason: '需要确认',
        decision_confidence: 0.55,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
        session_title: '闭包',
        user_preview: '什么是闭包？',
      },
    ]);
    vi.mocked(api.listKnowledgeArticles).mockResolvedValue([
      {
        id: 1,
        topic: '编程基础/闭包',
        path: 'LLM学习体系/编程基础-闭包.md',
        exists: true,
        size: 128,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
      },
    ]);
    vi.mocked(api.updateSettings).mockResolvedValue({
      ark_configured: true,
      obsidian_configured: true,
      obsidian_vault_path: 'D:\\Documents\\Obsidian Vault',
      ark_model: 'ark-code-latest',
      ark_base_url: 'https://ark.cn-beijing.volces.com/api/coding/v3',
      managed_folder: 'LLM学习体系',
      chat_history_limit: 8,
    });
    render(<App />);

    expect(await screen.findByText('闭包')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /知识地图/ }));
    expect(await screen.findByText('编程基础/闭包')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /配置向导/ }));
    fireEvent.change(screen.getByLabelText('历史窗口'), { target: { value: '8' } });
    fireEvent.click(screen.getByRole('button', { name: '保存配置' }));

    await waitFor(() => expect(api.updateSettings).toHaveBeenCalledWith(expect.objectContaining({ chat_history_limit: 8 })));
  });

  it('collapses secondary sidebar sections by default and toggles them', async () => {
    render(<App />);

    expect(await screen.findByText('ark-code-latest')).toBeInTheDocument();
    expect(screen.queryByLabelText('历史窗口')).not.toBeInTheDocument();
    expect(screen.queryByText('暂无知识文章')).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /配置向导/ }));
    expect(screen.getByLabelText('历史窗口')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: /配置向导/ }));
    expect(screen.queryByLabelText('历史窗口')).not.toBeInTheDocument();
  });

  it('switches the main workspace to a knowledge mind map', async () => {
    vi.mocked(api.listKnowledgeArticles).mockResolvedValue([
      {
        id: 1,
        topic: '编程基础/闭包',
        path: 'LLM学习体系/编程基础-闭包.md',
        exists: true,
        size: 128,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
      },
      {
        id: 2,
        topic: '编程基础/作用域',
        path: 'LLM学习体系/编程基础-作用域.md',
        exists: true,
        size: 256,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
      },
      {
        id: 3,
        topic: '人工智能/大模型',
        path: 'LLM学习体系/人工智能-大模型.md',
        exists: true,
        size: 512,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
      },
    ]);
    render(<App />);

    fireEvent.click(await screen.findByRole('button', { name: '思维导图' }));

    const mindMap = screen.getByRole('region', { name: '知识思维导图' });
    expect(mindMap).toBeInTheDocument();
    expect(within(mindMap).getByText('LLM学习体系')).toBeInTheDocument();
    expect(within(mindMap).getByText('编程基础')).toBeInTheDocument();
    expect(within(mindMap).getByText('闭包')).toBeInTheDocument();
    expect(within(mindMap).getByText('作用域')).toBeInTheDocument();
    expect(within(mindMap).getByText('人工智能')).toBeInTheDocument();
    expect(within(mindMap).getByText('大模型')).toBeInTheDocument();
    expect(screen.queryByPlaceholderText('输入一个学习问题...')).not.toBeInTheDocument();
  });

  it('does not surface clearly low-value legacy candidates for review', async () => {
    vi.mocked(api.listJobs).mockResolvedValue([
      {
        id: 9,
        session_id: 4,
        user_message_id: 8,
        assistant_message_id: 9,
        status: 'candidate',
        article_path: null,
        error: null,
        decision: 'candidate',
        decision_reason: '内容价值不明确，建议由用户选择是否沉淀',
        decision_confidence: 0.55,
        created_at: '2026-04-28T00:00:00Z',
        updated_at: '2026-04-28T00:00:00Z',
        session_title: 'please only reply OK',
        user_preview: 'please only reply OK',
      },
    ]);
    render(<App />);

    expect(await screen.findByText('暂无待审核内容')).toBeInTheDocument();
    expect(screen.queryByText('please only reply OK')).not.toBeInTheDocument();
  });
});
