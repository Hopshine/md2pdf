# Markdown 转 PDF 测试文档

这是一个用于测试 **md2pdf** 工具的示例文档，包含中文、代码高亮和 Mermaid 图表。

## 功能特性

- 支持中文字体渲染
- 代码块语法高亮
- Mermaid 流程图和图表
- 跨平台单体可执行文件

## 代码示例

### Python 代码

```python
def fibonacci(n: int) -> int:
    """计算斐波那契数列第 n 项"""
    if n <= 1:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)

# 测试
for i in range(10):
    print(f"F({i}) = {fibonacci(i)}")
```

### JavaScript 代码

```javascript
const greet = (name) => {
  console.log(`你好，${name}！`);
};

greet("世界");
```

## 表格示例

| 功能 | 支持 | 说明 |
|------|------|------|
| 中文 | ✓ | 使用系统字体 |
| 代码高亮 | ✓ | Pygments 渲染 |
| Mermaid | ✓ | 浏览器端渲染 |
| 数学公式 | ✗ | 暂不支持 |

## Mermaid 流程图

```mermaid
graph TD
    A[开始] --> B{选择文件}
    B -->|Markdown| C[读取内容]
    C --> D[转换为 HTML]
    D --> E[Chromium 渲染]
    E --> F[导出 PDF]
    F --> G[完成]
    B -->|取消| H[退出]
```

## Mermaid 时序图

```mermaid
sequenceDiagram
    participant 用户
    participant GUI
    participant 转换器
    participant Chromium
    
    用户->>GUI: 选择 MD 文件
    GUI->>转换器: 调用转换函数
    转换器->>转换器: 解析 Markdown
    转换器->>Chromium: 加载 HTML
    Chromium->>Chromium: 渲染图表
    Chromium->>转换器: 返回 PDF
    转换器->>GUI: 转换完成
    GUI->>用户: 显示结果
```

## 引用

> 简洁是可靠的前提。  
> — Edsger W. Dijkstra

## 列表

### 无序列表

- 第一项
- 第二项
  - 子项 2.1
  - 子项 2.2
- 第三项

### 有序列表

1. 安装依赖：`pip install -r requirements.txt`
2. 安装 Playwright 浏览器：`playwright install chromium`
3. 运行程序：`python md2pdf.py sample.md`
4. 或打包：`python build.py`

---

**测试完成！** 如果你看到这个 PDF，说明转换成功。
