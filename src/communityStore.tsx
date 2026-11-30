import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import type { CommunityPost, PostCategory, ShareComment, SharePost } from "./store";
import {
  addComment,
  createPost,
  deleteItem,
  fetchCommunity,
  likeItem,
  saveItem,
  unlikeItem,
  unsaveItem,
  updatePost,
} from "./api/community";
import { useAuth } from "./auth";
import { useApp } from "./store";

type CommunityContextValue = {
  shares: SharePost[];
  posts: CommunityPost[];
  shareLikes: string[];
  shareSaves: string[];
  shareComments: ShareComment[];
  postLikes: string[];
  postSaves: string[];
  postComments: ShareComment[];
  loading: boolean;
  refresh: () => Promise<void>;
  toggleShareLike: (id: string) => void;
  toggleShareSave: (id: string) => void;
  removeShareSaves: (ids: string[]) => void;
  addShareComment: (postId: string, text: string) => void;
  publishPost: (input: { title: string; category: PostCategory; body: string }) => Promise<boolean>;
  updatePost: (id: string, input: { title: string; category: PostCategory; body: string }) => Promise<boolean>;
  deletePost: (id: string) => void;
  togglePostLike: (id: string) => void;
  togglePostSave: (id: string) => void;
  addPostComment: (postId: string, text: string) => void;
};

const CommunityContext = createContext<CommunityContextValue | null>(null);

export function CommunityProvider({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  const { notify } = useApp();
  const [shares, setShares] = useState<SharePost[]>([]);
  const [posts, setPosts] = useState<CommunityPost[]>([]);
  const [shareLikes, setShareLikes] = useState<string[]>([]);
  const [shareSaves, setShareSaves] = useState<string[]>([]);
  const [shareComments, setShareComments] = useState<ShareComment[]>([]);
  const [postLikes, setPostLikes] = useState<string[]>([]);
  const [postSaves, setPostSaves] = useState<string[]>([]);
  const [postComments, setPostComments] = useState<ShareComment[]>([]);
  const [loading, setLoading] = useState(false);

  const refresh = useCallback(async () => {
    if (!user) {
      setShares([]);
      setPosts([]);
      setShareLikes([]);
      setShareSaves([]);
      setShareComments([]);
      setPostLikes([]);
      setPostSaves([]);
      setPostComments([]);
      return;
    }
    setLoading(true);
    try {
      const data = await fetchCommunity();
      setShares(data.shares);
      setPosts(data.posts);
      setShareLikes(data.shareLikes);
      setShareSaves(data.shareSaves);
      setShareComments(data.shareComments);
      setPostLikes(data.postLikes);
      setPostSaves(data.postSaves);
      setPostComments(data.postComments);
    } catch {
      notify("社区数据加载失败");
    } finally {
      setLoading(false);
    }
  }, [user, notify]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const handler = () => { void refresh(); };
    window.addEventListener("backend-data-changed", handler);
    return () => window.removeEventListener("backend-data-changed", handler);
  }, [refresh]);

  const toggleShareLike = useCallback((id: string) => {
    const liked = shareLikes.includes(id);
    setShareLikes((prev) => (liked ? prev.filter((item) => item !== id) : [id, ...prev]));
    void (liked ? unlikeItem(id) : likeItem(id)).catch(() => {
      setShareLikes((prev) => (liked ? [id, ...prev] : prev.filter((item) => item !== id)));
      notify("点赞失败");
    });
  }, [shareLikes, notify]);

  const toggleShareSave = useCallback((id: string) => {
    const saved = shareSaves.includes(id);
    setShareSaves((prev) => (saved ? prev.filter((item) => item !== id) : [id, ...prev]));
    void (saved ? unsaveItem(id) : saveItem(id)).catch(() => {
      setShareSaves((prev) => (saved ? [id, ...prev] : prev.filter((item) => item !== id)));
      notify("收藏失败");
    });
  }, [shareSaves, notify]);

  const removeShareSaves = useCallback((ids: string[]) => {
    const realIds = ids.filter((id) => !id.startsWith("resume:"));
    setShareSaves((prev) => prev.filter((id) => !realIds.includes(id)));
    void Promise.all(realIds.map((id) => unsaveItem(id))).catch(() => notify("取消收藏失败"));
  }, [notify]);

  const addShareComment = useCallback((postId: string, text: string) => {
    const body = text.trim();
    if (!body) return;
    void addComment(postId, body)
      .then(refresh)
      .catch(() => notify("评论失败"));
  }, [refresh, notify]);

  const publishPost = useCallback(async (input: { title: string; category: PostCategory; body: string }) => {
    try {
      await createPost(input);
      await refresh();
      notify("已发布帖子");
      return true;
    } catch {
      notify("发布失败");
      return false;
    }
  }, [refresh, notify]);

  const updatePostAction = useCallback(async (id: string, input: { title: string; category: PostCategory; body: string }) => {
    try {
      await updatePost(id, input);
      await refresh();
      notify("已保存帖子");
      return true;
    } catch {
      notify("保存失败");
      return false;
    }
  }, [refresh, notify]);

  const deletePost = useCallback((id: string) => {
    void deleteItem(id).then(refresh).catch(() => notify("删除失败"));
  }, [refresh, notify]);

  const togglePostLike = useCallback((id: string) => {
    const liked = postLikes.includes(id);
    setPostLikes((prev) => (liked ? prev.filter((item) => item !== id) : [id, ...prev]));
    void (liked ? unlikeItem(id) : likeItem(id)).catch(() => {
      setPostLikes((prev) => (liked ? [id, ...prev] : prev.filter((item) => item !== id)));
      notify("点赞失败");
    });
  }, [postLikes, notify]);

  const togglePostSave = useCallback((id: string) => {
    const saved = postSaves.includes(id);
    setPostSaves((prev) => (saved ? prev.filter((item) => item !== id) : [id, ...prev]));
    void (saved ? unsaveItem(id) : saveItem(id)).catch(() => {
      setPostSaves((prev) => (saved ? [id, ...prev] : prev.filter((item) => item !== id)));
      notify("收藏失败");
    });
  }, [postSaves, notify]);

  const addPostComment = useCallback((postId: string, text: string) => {
    const body = text.trim();
    if (!body) return;
    void addComment(postId, body)
      .then(refresh)
      .catch(() => notify("评论失败"));
  }, [refresh, notify]);

  const value = useMemo<CommunityContextValue>(() => ({
    shares,
    posts,
    shareLikes,
    shareSaves,
    shareComments,
    postLikes,
    postSaves,
    postComments,
    loading,
    refresh,
    toggleShareLike,
    toggleShareSave,
    removeShareSaves,
    addShareComment,
    publishPost,
    updatePost: updatePostAction,
    deletePost,
    togglePostLike,
    togglePostSave,
    addPostComment,
  }), [shares, posts, shareLikes, shareSaves, shareComments, postLikes, postSaves, postComments, loading, refresh, toggleShareLike, toggleShareSave, removeShareSaves, addShareComment, publishPost, updatePostAction, deletePost, togglePostLike, togglePostSave, addPostComment]);

  return <CommunityContext.Provider value={value}>{children}</CommunityContext.Provider>;
}

export function useCommunity() {
  const ctx = useContext(CommunityContext);
  if (!ctx) throw new Error("useCommunity 必须在 CommunityProvider 内使用");
  return ctx;
}
