export type AuthUser = {
  id: string;
  email: string;
  name: string;
  avatarFileId: string | null;
};

export type AuthProfile = {
  name: string;
  school: string;
  major: string;
  cohort: string;
  city: string;
  phone: string;
  contactEmail: string;
  statusText: string;
  background: string;
  salaryExpect: string;
  avatarFileId: string | null;
  directions: string[];
};

export type AuthPreferences = {
  currentResumeId: string | null;
  currentDraftId: string | null;
  nameStyleId: string;
  lastChecklistAt: string | null;
};

export type MeResponse = {
  user: AuthUser;
  profile: AuthProfile;
  preferences: AuthPreferences;
  token?: string | null;
};
