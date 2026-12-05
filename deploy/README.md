# 部署编排

三服务（LLM Gateway :8888 / Agent Dispatcher :8887 / Audit Logger :8886）的本地 Mock 编排。

## Docker 方式

```bash
docker compose up
curl http://127.0.0.1:8888/health
```

## 手动方式（纯标准库，无需 Docker）

```bash
python3 services/mock_service.py --name llm-gateway     --port 8888 &
python3 services/mock_service.py --name agent-dispatcher --port 8887 &
python3 services/mock_service.py --name audit-logger     --port 8886 &
```

## 安全提醒

Mock 服务仅用于本地联调，无鉴权。对外部署前必须完成 docs/06 的安全基线：
HTTPS 传输加密、OAuth2.0/OIDC 认证、HMAC 请求签名、存储加密。
服务地址与密钥走环境变量或密钥管理，不入代码仓。
