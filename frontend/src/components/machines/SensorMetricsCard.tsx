import { motion } from "framer-motion";
import { AlertTriangle, Gauge, Thermometer, Waves } from "lucide-react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { MachineMetricsDTO } from "@/types";

/**
 * Sensor telemetry with alert-aware coloring. Thresholds mirror the backend
 * business rules in MachineService (temp>85, vibration>6, rpm>2800) purely for
 * visual emphasis — the authoritative alerts come from `data.alerts`.
 */
export function SensorMetricsCard({ data }: { data: MachineMetricsDTO }) {
  const metrics = [
    {
      label: "Temperature",
      value: `${data.temperature.toFixed(1)}°C`,
      icon: Thermometer,
      hot: data.temperature > 85,
    },
    {
      label: "Vibration",
      value: `${data.vibration.toFixed(2)} mm/s`,
      icon: Waves,
      hot: data.vibration > 6,
    },
    {
      label: "RPM",
      value: data.rpm.toLocaleString(),
      icon: Gauge,
      hot: data.rpm > 2800,
    },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25, delay: 0.05 }}
    >
      <Card>
        <CardHeader>
          <CardTitle className="text-sm">Live sensor telemetry</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid grid-cols-3 gap-3">
            {metrics.map(({ label, value, icon: Icon, hot }) => (
              <div
                key={label}
                className={cn(
                  "rounded-lg border p-3",
                  hot ? "border-destructive/40 bg-destructive/5" : "bg-muted/30",
                )}
              >
                <div
                  className={cn(
                    "flex items-center gap-1.5 text-xs",
                    hot ? "text-destructive" : "text-muted-foreground",
                  )}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {label}
                </div>
                <p className="mt-1 font-mono text-base font-semibold">{value}</p>
              </div>
            ))}
          </div>

          {data.alerts.length > 0 ? (
            <div className="space-y-1.5">
              {data.alerts.map((alert) => (
                <div
                  key={alert}
                  className="flex items-start gap-2 rounded-md bg-destructive/10 px-3 py-2 text-xs text-destructive"
                >
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                  {alert}
                </div>
              ))}
            </div>
          ) : (
            <p className="text-xs text-muted-foreground">
              All sensor readings within nominal thresholds.
            </p>
          )}
        </CardContent>
      </Card>
    </motion.div>
  );
}
