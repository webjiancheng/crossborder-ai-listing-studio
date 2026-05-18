import { Input, Typography } from "antd";

export function PromptPreviewBox(props: { title?: string; value: string }) {
  return (
    <div>
      <Typography.Text type="secondary">{props.title ?? "Prompt预览"}</Typography.Text>
      <Input.TextArea value={props.value} autoSize={{ minRows: 3, maxRows: 8 }} readOnly style={{ marginTop: 6 }} />
    </div>
  );
}

