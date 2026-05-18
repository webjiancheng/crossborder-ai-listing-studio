import {
  AppstoreOutlined,
  CloudUploadOutlined,
  ExperimentOutlined,
  PictureOutlined,
  SettingOutlined,
  TableOutlined,
} from "@ant-design/icons";
import { ConfigProvider, Layout, Menu, Typography } from "antd";
import zhCN from "antd/locale/zh_CN";
import { useMemo, useState } from "react";

import { RawProductsPage, type RawProductsPageAction } from "./pages/RawProductsPage";
import { FineOperationPage } from "./pages/FineOperationPage";
import { LightMutationPage } from "./pages/LightMutationPage";
import { ImageProcessingPage } from "./pages/ImageProcessingPage";
import { ExportCenterPage } from "./pages/ExportCenterPage";
import { SettingsPage } from "./pages/SettingsPage";

type NavKey = "raw" | "fine" | "mutation" | "images" | "export" | "settings";

export default function App() {
  const [activeKey, setActiveKey] = useState<NavKey>("raw");
  const [activeRawProductId, setActiveRawProductId] = useState<number | null>(null);

  const menuItems = useMemo(
    () => [
      { key: "raw", icon: <TableOutlined />, label: "原始数据" },
      { key: "fine", icon: <ExperimentOutlined />, label: "产品精细化" },
      { key: "mutation", icon: <AppstoreOutlined />, label: "产品裂变" },
      { key: "images", icon: <PictureOutlined />, label: "图片处理" },
      { key: "export", icon: <CloudUploadOutlined />, label: "导出表格" },
      { key: "settings", icon: <SettingOutlined />, label: "设置" },
    ],
    [],
  );

  const content = useMemo(() => {
    if (activeKey === "raw") {
      return (
        <RawProductsPage
          onAction={(action: RawProductsPageAction) => {
            setActiveRawProductId(action.rawProductId);
            setActiveKey(action.type === "fine" ? "fine" : "mutation");
          }}
        />
      );
    }
    if (activeKey === "fine") {
      return (
        <FineOperationPage
          rawProductId={activeRawProductId}
          onBackToRaw={() => setActiveKey("raw")}
          onGoExport={() => setActiveKey("export")}
        />
      );
    }
    if (activeKey === "mutation") {
      return (
        <LightMutationPage
          rawProductId={activeRawProductId}
          onBackToRaw={() => setActiveKey("raw")}
          onGoExport={() => setActiveKey("export")}
        />
      );
    }
    if (activeKey === "images") {
      return <ImageProcessingPage />;
    }
    if (activeKey === "export") {
      return <ExportCenterPage />;
    }
    return <SettingsPage />;
  }, [activeKey, activeRawProductId]);

  return (
    <ConfigProvider locale={zhCN}>
      <Layout style={{ minHeight: "100vh" }}>
        <Layout.Sider width={220} theme="light">
          <div style={{ padding: 16 }}>
            <Typography.Title level={5} style={{ margin: 0 }}>
              Listing Studio
            </Typography.Title>
            <Typography.Text type="secondary">个人电商版</Typography.Text>
          </div>
          <Menu
            mode="inline"
            selectedKeys={[activeKey]}
            items={menuItems}
            onClick={(e) => setActiveKey(e.key as NavKey)}
          />
        </Layout.Sider>
        <Layout.Content style={{ padding: 20 }}>{content}</Layout.Content>
      </Layout>
    </ConfigProvider>
  );
}

