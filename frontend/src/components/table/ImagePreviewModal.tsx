import { Image, Modal } from "antd";

export function ImagePreviewModal(props: {
  open: boolean;
  title?: string;
  urls: string[];
  onClose: () => void;
}) {
  return (
    <Modal open={props.open} title={props.title ?? "图片预览"} footer={null} onCancel={props.onClose} width={920}>
      <Image.PreviewGroup items={props.urls}>
        <div style={{ display: "grid", gridTemplateColumns: "repeat(4, 1fr)", gap: 12 }}>
          {props.urls.map((url) => (
            <Image key={url} src={url} width="100%" style={{ borderRadius: 10, objectFit: "cover" }} />
          ))}
        </div>
      </Image.PreviewGroup>
    </Modal>
  );
}

