import { z } from "zod";

const uuid = z.string().uuid();
const timestamp = z.string().datetime({ offset: true });

export const realtimeEventSchema = z.object({
  event_id: uuid,
  event: z.enum([
    "TABLE_AVAILABILITY_CHANGED",
    "BOOKING_CONFIRMED",
    "BOOKING_EXPIRED",
    "BOOKING_CANCELLED",
    "CUSTOMER_CHECKED_IN",
    "CUSTOMER_CHECKED_OUT",
    "TABLE_STATUS_CHANGED",
    "MENU_CATALOG_CHANGED",
  ]),
  schema_version: z.literal(1),
  branch_id: uuid,
  table_id: uuid.optional(),
  status: z.enum(["AVAILABLE", "RESERVED", "OCCUPIED", "CLEANING", "UNAVAILABLE"]).optional(),
  start_at: timestamp.optional(),
  end_at: timestamp.optional(),
  timestamp,
  refresh_required: z.boolean(),
}).strict();

export const joinRequestSchema = z.object({ branch_id: uuid }).strict();
export const leaveRequestSchema = z.object({ branch_id: uuid }).strict();
