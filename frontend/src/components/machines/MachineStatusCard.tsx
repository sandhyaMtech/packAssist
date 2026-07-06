import { motion } from "framer-motion";
import { Clock, MapPin, Wrench } from "lucide-react";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { StatusBadge } from "./StatusBadge";
import type { MachineStatusDTO } from "@/types";

/** Identity + status summary for one machine (from get_machine_status). */
export function MachineStatusCard({ data }: { data: MachineStatusDTO }) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
    >
      <Card>
        <CardHeader className="flex-row items-start justify-between space-y-0">
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
              Machine #{data.machine_id}
            </p>
            <p className="text-lg font-semibold tracking-tight">{data.machine_name}</p>
          </div>
          <StatusBadge status={data.status} />
        </CardHeader>
        <CardContent className="grid grid-cols-2 gap-3 text-sm">
          <Field icon={<MapPin className="h-4 w-4" />} label="Line" value={data.production_line} />
          <Field
            icon={<Clock className="h-4 w-4" />}
            label="Operating hrs"
            value={data.operating_hours.toLocaleString()}
          />
          <Field
            icon={<Wrench className="h-4 w-4" />}
            label="Last service"
            value={data.last_service_date ?? "—"}
            className="col-span-2"
          />
        </CardContent>
      </Card>
    </motion.div>
  );
}

function Field({
  icon,
  label,
  value,
  className,
}: {
  icon: React.ReactNode;
  label: string;
  value: string;
  className?: string;
}) {
  return (
    <div className={className}>
      <div className="flex items-center gap-1.5 text-xs text-muted-foreground">
        {icon}
        {label}
      </div>
      <p className="mt-0.5 font-medium">{value}</p>
    </div>
  );
}
