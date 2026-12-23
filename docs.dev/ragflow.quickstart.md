# RAGFlow v0.27.3 快速开始

以下步骤适用于该版本的默认 CPU Compose。先准备 Docker 和 Docker Compose。使用默认 Elasticsearch 时，在 Docker 所在的 Linux 主机上确认 `vm.max_map_count` 至少为 262144。参见[构建与部署](ragflow.build.md)。

```bash
git clone --branch v0.27.3 --depth 1 https://github.com/infiniflow/ragflow.git ragflow-v0.27.3
cd ragflow-v0.27.3/docker
```

首次启动前，在 `docker/.env` 中把示例 `ADMIN_DEFAULT_PASSWORD=admin` 换成自己的密码。确认镜像为 `infiniflow/ragflow:v0.27.3`。

```bash
docker compose up -d
docker compose ps
curl -fsS http://localhost/api/v1/system/healthz
```

## 登录并完成首次问答

1. 打开 `http://localhost/admin`，使用初始管理员账号 `admin@ragflow.io` 登录。
2. 在管理界面创建普通用户，或通过业务页面注册。默认配置启用了 `REGISTER_ENABLED=1`。
3. 以普通用户打开 `http://localhost/`，配置并验证聊天和 Embedding 模型，再设置默认值。参见[模型设置](ragflow.model-setting.md)。
4. 新建知识库，上传一份文档并等待解析完成。创建聊天助手并绑定该知识库，提问后核对答案与引用。
5. 如需接入程序，在普通用户界面创建 RAGFlow API Key，按[问答 API](ragflow.api.md)调用。

网页打不开时先用 `docker compose ps` 和 `docker compose logs --tail=100 ragflow-cpu` 检查容器。页面可访问但文档未完成入库时，检查解析日志和 Embedding 服务连通性。[服务与端口](ragflow.deps.md)

## 首次管理员初始化

默认 Compose 启动 Python Admin。可用 `DEFAULT_SUPERUSER_EMAIL` 指定初始邮箱。密码优先使用 `ADMIN_DEFAULT_PASSWORD`，其次是 `DEFAULT_SUPERUSER_PASSWORD`。两者均为空时，生成密码并尝试写入 `logs/admin_bootstrap_password.txt`，权限为 `0600`。已有管理员的密码通过账号管理修改。[Python 初始化源码](https://github.com/infiniflow/ragflow/blob/v0.27.3/admin/server/auth.py#L105-L237)
