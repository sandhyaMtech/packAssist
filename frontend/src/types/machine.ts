/**
 * Machine-domain response models — mirror the backend Pydantic DTOs in
 * `app/schemas/machine.py`. Field names/values match exactly so tool-result
 * JSON parses straight into these types.
 */

export type ProductionLine = "Line-A" | "Line-B" | "Line-C" | "Line-D" | "Line-E";

export type MachineStatus = "running" | "idle" | "maintenance" | "down";

/** app.schemas.machine.MachineStatusDTO */
export interface MachineStatusDTO {
  machine_id: number;
  machine_name: string;
  production_line: ProductionLine;
  status: MachineStatus;
  operating_hours: number;
  last_service_date: string | null;
}

/** app.schemas.machine.MachineMetricsDTO */
export interface MachineMetricsDTO {
  machine_id: number;
  machine_name: string;
  status: MachineStatus;
  temperature: number;
  vibration: number;
  rpm: number;
  operating_hours: number;
  alerts: string[];
}

/** app.schemas.machine.RunningMachineDTO */
export interface RunningMachineDTO {
  machine_id: number;
  machine_name: string;
  production_line: ProductionLine;
  temperature: number;
  vibration: number;
  rpm: number;
}

export type JobPriority = "low" | "medium" | "high" | "critical";
export type JobStatus = "pending" | "in_progress" | "completed" | "cancelled";

/** app.schemas.machine.JobDTO */
export interface JobDTO {
  job_id: number;
  product: string;
  quantity: number;
  priority: JobPriority;
  status: JobStatus;
  due_date: string;
  assigned_machine: number;
}

/** app.schemas.machine.JobQueueDTO */
export interface JobQueueDTO {
  line: ProductionLine;
  count: number;
  jobs: JobDTO[];
}

/** app.schemas.machine.DowntimeLogDTO */
export interface DowntimeLogDTO {
  event_id: number;
  machine_id: number;
  reason: string;
  start_time: string;
  machine_status: MachineStatus;
  message: string;
}
