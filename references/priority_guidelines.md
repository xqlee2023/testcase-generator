# Test Case Priority Classification Guidelines

## Priority Definition

| Priority | Label  | Meaning                                  | Release Impact              |
|----------|--------|------------------------------------------|-----------------------------|
| Smoke    | 🔴 冒烟 | Core flow must pass before any testing   | Blocking: cannot release    |
| P0       | 🔴 严重 | Critical feature, must test each build   | Blocking: cannot release    |
| P1       | 🟡 高   | Important feature, high user impact      | Should pass before release  |
| P2       | 🔵 中   | Normal feature, edge cases               | Can defer if needed         |
| P3       | ⚪ 低   | Minor, cosmetic, rare scenarios          | Nice to have                |

## Classification Criteria

### Smoke (冒烟测试)
Identify by matching these characteristics:
- Core business flow (注册、登录、支付、主流程)
- Must-pass for any testing to proceed
- High frequency usage paths
- **Typical scenarios**: User login/logout, payment complete, core data creation

### P0 (Critical)
Identify by matching these characteristics:
- CRUD operations on primary business objects
- Data integrity scenarios
- Approval/rejection workflows
- Search/query core modules
- **Typical scenarios**: Create order, approve request, delete account, import data

### P1 (High)
Identify by matching these characteristics:
- Secondary features with significant user base
- List/detail views with filtering
- Batch operations
- Configuration and settings
- **Typical scenarios**: Paginated list, filter results, batch export, update settings

### P2 (Medium)
Identify by matching these characteristics:
- UI/UX verification
- Input validation (except critical paths)
- Boundary value testing
- Error message display
- **Typical scenarios**: Verify UI elements, check input limits, confirm wording

### P3 (Low)
Identify by matching these characteristics:
- Compatibility testing (browser, device)
- Performance/load testing
- Security penetration testing
- Recovery/failover scenarios
- **Typical scenarios**: Cross-browser rendering, 100 concurrent users, SQL injection

## Automation Priority Mapping

| Manual Priority | Automation Priority | Automation Timing |
|:---------------:|:------------------:|:-----------------:|
| Smoke           | Must automate      | Before release    |
| P0              | Must automate      | Before release    |
| P1              | Should automate    | Within 1 sprint   |
| P2              | Nice to automate   | When stable       |
| P3              | Rarely automate    | On demand         |

## Priority Assignment Examples

| Test Scenario                          | Priority | Rationale                     |
|----------------------------------------|:--------:|-------------------------------|
| 用户使用正确密码登录                    | Smoke    | Core flow, blocks everything  |
| 用户登录失败超过5次被锁定              | P0       | Security, business rule       |
| 登录页面的「记住我」功能                | P2       | Convenience, not critical     |
| 登录页的忘记密码链接跳转                | P2       | Secondary flow                |
| 登录页在IE11浏览器下的显示              | P3       | Browser compatibility         |
| 创建订单-选择商品-填写地址-支付完成     | Smoke    | Complete core flow            |
| 创建订单时使用优惠券                    | P1       | Important but not core path   |
| 创建订单时商品库存不足提示              | P2       | Edge case                     |
| 订单列表按时间排序                      | P1       | Common user action            |
| 订单列表在高并发下的响应时间            | P3       | Performance, separate scope   |
