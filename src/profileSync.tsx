import { useEffect, useRef } from "react";
import type { Profile } from "./data";
import { useAuth } from "./auth";
import { useApp } from "./store";

function avatarUrl(fileId: string | null) {
  return fileId ? `/api/v1/files/${fileId}/content` : "";
}

export function ProfileSync() {
  const { user, profile: account } = useAuth();
  const { profile, updateProfile } = useApp();
  const profileRef = useRef(profile);
  const lastAccount = useRef("");
  profileRef.current = profile;

  useEffect(() => {
    if (!user || !account) return;
    const signature = JSON.stringify(account);
    if (signature === lastAccount.current) return;
    lastAccount.current = signature;
    const next: Profile = {
      name: account.name,
      school: account.school,
      major: account.major,
      cohort: account.cohort,
      city: account.city,
      phone: account.phone,
      email: account.contactEmail,
      status: account.statusText,
      background: account.background,
      directions: account.directions,
      salaryExpect: account.salaryExpect,
      avatar: avatarUrl(account.avatarFileId),
    };
    const current = profileRef.current;
    const changed =
      current.name !== next.name ||
      current.school !== next.school ||
      current.major !== next.major ||
      current.cohort !== next.cohort ||
      current.city !== next.city ||
      current.phone !== next.phone ||
      current.email !== next.email ||
      current.status !== next.status ||
      current.background !== next.background ||
      current.salaryExpect !== next.salaryExpect ||
      current.avatar !== next.avatar ||
      JSON.stringify(current.directions) !== JSON.stringify(next.directions);
    if (changed) updateProfile(next);
  }, [user, account, updateProfile]);

  return null;
}
