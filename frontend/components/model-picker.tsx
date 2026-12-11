import { Field } from "./field";
import { Select } from "./select";

function modelSource(model: string): "cloud" | "local" | "openai" {
  const normalized = model.trim().toLowerCase();
  if (normalized.endsWith(":openai")) return "openai";
  if (normalized.endsWith(":local")) {
    return "local";
  }
  return "cloud";
}

export function ModelPicker({
  label,
  options,
  selected,
  onSelectedChange,
  disabled = false
}: {
  label: string;
  options: string[];
  selected: string;
  onSelectedChange: (value: string) => void;
  disabled?: boolean;
}) {
  const cloudModels: string[] = [];
  const localModels: string[] = [];
  const openaiModels: string[] = [];
  for (const model of options) {
    if (modelSource(model) === "openai") {
      openaiModels.push(model);
    } else if (modelSource(model) === "local") {
      localModels.push(model);
    } else {
      cloudModels.push(model);
    }
  }

  return (
    <Field label={label}>
      <Select value={selected} onChange={(event) => onSelectedChange(event.target.value)} disabled={disabled}>
        <option value="">Select from model list</option>
        {openaiModels.length ? <optgroup label="OPENAI COMPATIBLE SERVER">
          {openaiModels.map((model) => <option key={model} value={model}>{model}</option>)}
        </optgroup> : null}
        {localModels.length ? (
          <optgroup label="----- LOCAL MODELS -----">
            {localModels.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </optgroup>
        ) : null}
        {cloudModels.length ? (
          <optgroup label="----- CLOUD MODELS -----">
            {cloudModels.map((model) => (
              <option key={model} value={model}>
                {model}
              </option>
            ))}
          </optgroup>
        ) : null}
      </Select>
    </Field>
  );
}
