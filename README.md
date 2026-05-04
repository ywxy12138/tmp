# 规则解释器与 TCP 对局示例

这是一个根据当前文件夹内两份 Markdown 规则说明实现的 Python 规则解释器和 TCP 多客户端对局示例。

## 运行

启动服务端：

```bash
python run_server.py --host 127.0.0.1 --port 8765 --rule sample_rule.json
```

启动两个客户端：

```bash
python run_client.py --host 127.0.0.1 --port 8765 --player-id 1 --name Alice
python run_client.py --host 127.0.0.1 --port 8765 --player-id 2 --name Bob
```

客户端在提示时直接回车会启用自动选择：
- 出牌时自动选择点数最大的牌
- 动作时自动选择第一个选项

## 结构

- `src/rule_engine/models.py`: 规则数据模型与 JSON 加载
- `src/rule_engine/engine.py`: 规则解释器与对局执行
- `src/rule_engine/runtime.py`: 对局运行时状态
- `src/rule_engine/net/server.py`: TCP 服务端
- `src/rule_engine/net/client.py`: TCP 客户端
- `sample_rule.json`: 可运行示例规则

