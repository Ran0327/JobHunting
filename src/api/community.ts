import type { CommunityPost, PostCategory, ShareComment, SharePost } from "../store";
import { api } from "./client";

export type ApiCommunityItem = {
  id: string;
  kind: "resume_share" | "post";
  title: string;
  category: string | null;
  body: string | null;
  excerpt: string | null;
  snapshotTarget: string | null;
  snapshotBody: string | null;
  resumeId: string | null;
  resumeDraftId: string | null;
  authorName: string;
  authorAvatarFileId: string | null;
  likeCount: number;
  commentCount: number;
  likedByMe: boolean;
  savedByMe: boolean;
  createdAt: string | null;
  updatedAt: string | null;
};

export type ApiComment = {
  id: string;
  body: string;
  authorName: string;
  authorAvatarFileId: string | null;
  createdAt: string | null;
};

export type ApiCommunityList = {
  items: ApiCommunityItem[];
  total: number;
  page: number;
  pageSize: number;
};

const CATEGORY_TO_CN: Record<string, PostCategory> = {
  experience: "求职经验",
  interview: "面试交流",
  qa: "求职问答",
  other: "其他",
};
const CN_TO_CATEGORY: Record<PostCategory, string> = {
  求职经验: "experience",
  面试交流: "interview",
  求职问答: "qa",
  其他: "other",
};

export function displayTime(value: string | null) {
  if (!value) return "";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "";
  return `${date.getMonth() + 1}月${date.getDate()}日`;
}

export function toShare(item: ApiCommunityItem): SharePost {
  return {
    id: item.id,
    title: item.title,
    excerpt: item.excerpt ?? "",
    body: item.snapshotBody ?? item.excerpt ?? "",
    at: displayTime(item.createdAt),
    draftId: item.resumeDraftId ?? undefined,
    createdAt: item.createdAt ?? undefined,
    authorName: item.authorName,
    authorAvatarFileId: item.authorAvatarFileId ?? undefined,
  };
}

export function toPost(item: ApiCommunityItem): CommunityPost {
  return {
    id: item.id,
    title: item.title,
    category: CATEGORY_TO_CN[item.category ?? ""] ?? "其他",
    body: item.body ?? "",
    at: displayTime(item.createdAt),
    updatedAt: item.updatedAt && item.updatedAt !== item.createdAt ? displayTime(item.updatedAt) : undefined,
    createdAt: item.createdAt ?? undefined,
    authorName: item.authorName,
    authorAvatarFileId: item.authorAvatarFileId ?? undefined,
  };
}

export function toComment(item: ApiComment, postId: string): ShareComment {
  return {
    id: item.id,
    postId,
    text: item.body,
    at: displayTime(item.createdAt),
    authorName: item.authorName,
    authorAvatarFileId: item.authorAvatarFileId ?? undefined,
  };
}

export async function fetchCommunity() {
  const list = await api.get<ApiCommunityList>("/community/items?page=1&pageSize=50");
  const comments = await Promise.all(
    list.items.map(async (item) => ({
      item,
      comments: await api.get<ApiComment[]>(`/community/items/${item.id}/comments`),
    })),
  );
  const shares = list.items.filter((item) => item.kind === "resume_share").map(toShare);
  const posts = list.items.filter((item) => item.kind === "post").map(toPost);
  const shareLikes = list.items.filter((item) => item.kind === "resume_share" && item.likedByMe).map((item) => item.id);
  const postLikes = list.items.filter((item) => item.kind === "post" && item.likedByMe).map((item) => item.id);
  const shareSaves = list.items.filter((item) => item.kind === "resume_share" && item.savedByMe).map((item) => item.id);
  const postSaves = list.items.filter((item) => item.kind === "post" && item.savedByMe).map((item) => item.id);
  const shareComments: ShareComment[] = [];
  const postComments: ShareComment[] = [];
  for (const row of comments) {
    const target = row.item.kind === "resume_share" ? shareComments : postComments;
    target.push(...row.comments.map((comment) => toComment(comment, row.item.id)));
  }
  return { shares, posts, shareLikes, postLikes, shareSaves, postSaves, shareComments, postComments };
}

export async function createPost(input: { title: string; category: PostCategory; body: string }) {
  return api.post("/community/posts", {
    ...input,
    category: CN_TO_CATEGORY[input.category],
    clientRequestId: crypto.randomUUID(),
  });
}

export async function updatePost(id: string, input: { title: string; category: PostCategory; body: string }) {
  return api.patch(`/community/items/${id}`, {
    ...input,
    category: CN_TO_CATEGORY[input.category],
  });
}

export async function deleteItem(id: string) {
  return api.delete(`/community/items/${id}`);
}

export async function addComment(itemId: string, body: string) {
  return api.post(`/community/items/${itemId}/comments`, { body });
}

export async function deleteComment(itemId: string, commentId: string) {
  return api.delete(`/community/items/${itemId}/comments/${commentId}`);
}

export async function likeItem(itemId: string) {
  return api.put(`/community/items/${itemId}/like`);
}

export async function unlikeItem(itemId: string) {
  return api.delete(`/community/items/${itemId}/like`);
}

export async function saveItem(itemId: string) {
  return api.put(`/community/items/${itemId}/save`);
}

export async function unsaveItem(itemId: string) {
  return api.delete(`/community/items/${itemId}/save`);
}
