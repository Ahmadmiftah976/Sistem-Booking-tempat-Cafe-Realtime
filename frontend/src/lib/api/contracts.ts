/** Read contracts mirror the implemented Pydantic response schemas. */
export type BranchResponse = {
  id: string;
  organization_id: string;
  name: string;
  address: string;
  timezone: string;
  is_active: boolean;
  created_at: string;
};

export type AvailabilityTableResponse = {
  id: string;
  branch_id: string;
  table_code: string;
  capacity: number;
  operational_status: string;
};

export type AvailabilityResponse = {
  branch_id: string;
  start_at: string;
  end_at: string;
  guest_count: number;
  tables: AvailabilityTableResponse[];
};
