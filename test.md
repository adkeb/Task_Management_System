# 测试结果报告

## 运行环境

- Python: 3.10
- pytest: 最新版本
- 运行时间: 0.78s
- 运行日期: 2026-05-27

## 测试结果总览

```
============================== 59 passed in 0.78s ==============================
```

**状态: ✅ 全部通过 (59/59)**

---

## 测试详情

### Lab3 专项测试

| 测试文件 | 测试用例 | 状态 |
|----------|----------|------|
| `test_dependency_isolation.py` | 8 | ✅ PASSED |
| `test_member_leave.py` | 3 | ✅ PASSED |
| `test_owner_transfer_and_dissolve.py` | 4 | ✅ PASSED |
| `test_team_dependency_permissions.py` | 3 | ✅ PASSED |

### 基础测试

| 测试文件 | 测试用例 | 状态 |
|----------|----------|------|
| `test_migration_boundary.py` | 7 | ✅ PASSED |
| `test_stage1_models_and_dto.py` | 5 | ✅ PASSED |
| `test_stage2_dag_and_graph.py` | 6 | ✅ PASSED |
| `test_stage3_concurrency_and_restrict.py` | 7 | ✅ PASSED |
| `test_stage4_lifecycle_and_security.py` | 5 | ✅ PASSED |
| `test_task_service.py` | 2 | ✅ PASSED |
| `test_team_task_api.py` | 2 | ✅ PASSED |

---

## 测试覆盖范围

### 1. 任务依赖关系 (14 项)
- ✅ 环路检测 (DFS 算法)
- ✅ 作用域隔离 (个人/团队任务)
- ✅ DTO 序列化
- ✅ 依赖图接口
- ✅ 深度防御 (MAX_DEPTH=20)

### 2. 删除任务时的依赖处理 (3 项)
- ✅ 有后继时禁止删除
- ✅ 无后继时安全删除
- ✅ 审计日志记录

### 3. 成员离开与权限撤销 (5 项)
- ✅ 离开后立即 403 权限失效
- ✅ 未完成任务 assignee 置空
- ✅ 成员正常离开
- ✅ Owner 离开限制

### 4. Owner 转让与团队解散 (6 项)
- ✅ 所有权转让角色变更
- ✅ 已完成任务允许转让
- ✅ 解散团队返回 403
- ✅ 已解散团队任务过滤

### 5. 数据库迁移兼容性 (7 项)
- ✅ 迁移幂等性
- ✅ 新成员数据库读写
- ✅ 旧成员默认 active 状态
- ✅ 旧成员 left_at 为 null
- ✅ 个人任务可读性
- ✅ 团队成员关系可读性
- ✅ 用户认证功能

### 6. 并发与悲观锁 (7 项)
- ✅ DONE 状态前置检查
- ✅ 无依赖时 DONE 成功
- ✅ 锁机制验证所有前置节点
- ✅ 删除阻断 (有后继)
- ✅ 删除成功 (无后继)
- ✅ 审计日志输出

### 7. 模型与 DTO (5 项)
- ✅ 重复依赖拒绝
- ✅ 自环拒绝
- ✅ DTO 节点字段完整性
- ✅ 依赖树序列化结构
- ✅ Task 模型无 get_dependency_tree 方法 (职责分离)

### 8. 任务服务 (2 项)
- ✅ Member 可更新自己负责的任务状态
- ✅ Member 不能更新团队任务标题

### 9. 团队任务 API (2 项)
- ✅ 创建团队任务成功
- ✅ 无效参数返回 400

---

## 测试命令

```bash
cd backend
python3 -m pytest tests/ -v
```

---

## 结论

所有 59 个测试用例全部通过，覆盖了 Lab3 要求的核心功能：

1. **任务依赖关系** - 环路检测、作用域隔离、状态约束
2. **删除任务处理** - 有后继阻断策略
3. **成员生命周期** - 离开/移除后权限失效与任务处理
4. **团队解散** - 任务转个人、数据过滤
5. **并发安全** - 悲观锁机制验证
