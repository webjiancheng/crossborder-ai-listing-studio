import { Badge, Image, Space, Typography } from "antd";

function isHttpUrl(value: string): boolean {
  return /^https?:\/\//i.test(value);
}

function buildStorageUrl(path?: string | null): string {
  if (!path) return "";
  if (isHttpUrl(path)) return path;
  return path.startsWith("/") ? path : `/${path}`;
}

export function ProductImageCell(props: {
  src?: string | null;
  count?: number;
  label?: string;
  size?: number;
}) {
  const size = props.size ?? 48;
  const src = buildStorageUrl(props.src ?? "");
  const hasSrc = Boolean(src);
  return (
    <Space size={8}>
      <Badge count={props.count ?? 0} size="small" offset={[-6, 6]}>
        <Image
          width={size}
          height={size}
          src={hasSrc ? src : undefined}
          style={{ objectFit: "cover", borderRadius: 8 }}
          fallback="data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='64'%20height='64'%3E%3Crect%20width='100%25'%20height='100%25'%20fill='%23f0f0f0'/%3E%3Ctext%20x='50%25'%20y='50%25'%20dominant-baseline='middle'%20text-anchor='middle'%20fill='%23999'%20font-size='10'%3ENO%20IMG%3C/text%3E%3C/svg%3E"
          preview={hasSrc}
        />
      </Badge>
      {props.label ? (
        <Typography.Text ellipsis style={{ maxWidth: 220 }}>
          {props.label}
        </Typography.Text>
      ) : null}
    </Space>
  );
}

