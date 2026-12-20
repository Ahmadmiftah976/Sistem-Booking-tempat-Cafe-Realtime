import { apiRequest } from "./client";
import type { BranchResponse } from "./contracts";

export type OrganizationResponse = { id: string; name: string; is_active: boolean; created_at: string };
export type MenuResponse = { id: string; branch_id: string; name: string; description: string | null; price: string; is_available: boolean; created_at: string };

export const getOrganizations = () => apiRequest<OrganizationResponse[]>("/api/v1/organizations");
export const getBranches = () => apiRequest<BranchResponse[]>("/api/v1/branches");
export const getBranch = (id: string) => apiRequest<BranchResponse>(`/api/v1/branches/${encodeURIComponent(id)}`);
export const getMenus = (id: string) => apiRequest<MenuResponse[]>(`/api/v1/branches/${encodeURIComponent(id)}/menus`);
