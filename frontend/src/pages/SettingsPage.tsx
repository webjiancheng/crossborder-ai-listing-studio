import { Button, Card, Space, Table, Tabs, Typography, message } from "antd";
import { useEffect, useMemo, useState } from "react";

import { apiClient, type ExportFieldConfigPageResponse } from "../lib/api";

export function SettingsPage() {
  const [loading, setLoading] = useState(false);
  const [exportFields, setExportFields] = useState<ExportFieldConfigPageResponse | null>(null);

  useEffect(() => {
    void (async () => {
      setLoading(true);
      try {
        const resp = await apiClient.listExportFieldConfigs("temu", "non_apparel");
        setExportFields((await resp.json()) as ExportFieldConfigPageResponse);
      } catch {
        setExportFields(null);
      } finally {
        setLoading(false);
      }
    })();
  }, []);

  const exportFieldRows = useMemo(() => exportFields?.fields ?? [], [exportFields]);

  return (
    <Space direction="vertical" style={{ width: "100%" }} size={12}>
      <Typography.Title level={4} style={{ margin: 0 }}>
        设置
      </Typography.Title>

      <Tabs
        items={[
          {
            key: "template",
            label: "类目树/包装清单",
            children: (
              <Card loading={loading}>
                <Space direction="vertical" style={{ width: "100%" }}>
                  <Typography.Text type="secondary">
                    类目ID与包装清单必须来自模板导入（模板Sheet：类目ID / 包装清单）。第一版保留导入入口与校验提示。
                  </Typography.Text>
                  <Space>
                    <Button
                      onClick={() => message.info("TODO: 调用后端模板导入接口，导入类目树与包装清单")}
                    >
                      导入模板数据
                    </Button>
                    <Button onClick={() => message.info("TODO: 查看类目树（Tree/Table）")} disabled>
                      查看类目树
                    </Button>
                    <Button onClick={() => message.info("TODO: 查看包装清单（Table + 搜索）")} disabled>
                      查看包装清单
                    </Button>
                  </Space>
                </Space>
              </Card>
            ),
          },
          {
            key: "export-fields",
            label: "导出字段配置",
            children: (
              <Card loading={loading}>
                <Table
                  rowKey="id"
                  size="small"
                  dataSource={exportFieldRows}
                  pagination={{ pageSize: 12 }}
                  columns={[
                    { title: "字段Key", dataIndex: "field_key", width: 180 },
                    { title: "模板字段", dataIndex: "field_label", width: 220 },
                    { title: "source_path", dataIndex: "source_path", width: 260, render: (v) => v || "-" },
                    { title: "required", dataIndex: "required", width: 100, render: (v) => (v ? "是" : "否") },
                    { title: "validator_rule", dataIndex: "validator_rule", render: (v) => v || "-" },
                  ]}
                />
              </Card>
            ),
          },
          {
            key: "models",
            label: "模型设置",
            children: (
              <Card>
                <Typography.Text type="secondary">TODO: 模型Provider配置（MockProvider优先）。</Typography.Text>
              </Card>
            ),
          },
          {
            key: "prompts",
            label: "Prompt设置",
            children: (
              <Card>
                <Typography.Text type="secondary">TODO: Prompt模板管理与预览。</Typography.Text>
              </Card>
            ),
          },
        ]}
      />
    </Space>
  );
}

