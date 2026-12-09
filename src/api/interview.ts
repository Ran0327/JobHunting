import { api } from "./client";

export type InterviewReviewInput = {
  question: string;
  kind?: string;
  guide?: string;
  direction?: string;
  answer: string;
};

export type InterviewReviewResult = { review: string };

export function reviewInterviewAnswer(input: InterviewReviewInput) {
  return api.post<InterviewReviewResult>("/interview/review", input);
}
