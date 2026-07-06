import { useState } from "react";
import { ChevronDown, ChevronUp, Search } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";

interface AssetSelectorProps {
  max: number;
  loading?: boolean;
  onLoad: (machineId: number) => void;
}

/**
 * Operator asset picker: choose a machine id (1..max) and load its live
 * snapshot. The field accepts free typing (including temporarily empty) and only
 * normalizes to a valid 1..max value on blur / load / stepper — so it's fully
 * editable, not locked to a single value.
 */
export function AssetSelector({ max, loading, onLoad }: AssetSelectorProps) {
  const [text, setText] = useState("1");

  const bound = Math.max(1, Number.isFinite(max) ? max : 20);

  const parsed = (): number => {
    const n = parseInt(text, 10);
    if (Number.isNaN(n)) return 1;
    return Math.min(bound, Math.max(1, n));
  };

  const step = (delta: number) => setText(String(Math.min(bound, Math.max(1, parsed() + delta))));

  const submit = () => {
    const v = parsed();
    setText(String(v));
    onLoad(v);
  };

  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center rounded-md border border-input bg-background">
        <span className="pl-3 pr-1 text-xs font-medium text-muted-foreground">Machine</span>
        <Input
          type="text"
          inputMode="numeric"
          value={text}
          onChange={(e) => setText(e.target.value.replace(/[^0-9]/g, ""))}
          onBlur={() => setText(String(parsed()))}
          onKeyDown={(e) => e.key === "Enter" && submit()}
          className="h-9 w-14 border-0 text-center shadow-none focus-visible:ring-0"
          aria-label="Machine id"
        />
        <div className="flex flex-col border-l">
          <button
            type="button"
            className="px-1.5 py-0.5 text-muted-foreground hover:text-foreground"
            onClick={() => step(1)}
            aria-label="Increment machine id"
          >
            <ChevronUp className="h-3 w-3" />
          </button>
          <button
            type="button"
            className="px-1.5 py-0.5 text-muted-foreground hover:text-foreground"
            onClick={() => step(-1)}
            aria-label="Decrement machine id"
          >
            <ChevronDown className="h-3 w-3" />
          </button>
        </div>
      </div>
      <Button onClick={submit} disabled={loading}>
        <Search className="h-4 w-4" />
        {loading ? "Loading…" : "Load asset"}
      </Button>
    </div>
  );
}
