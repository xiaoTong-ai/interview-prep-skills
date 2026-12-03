---
type: problem
id: two-sum
title: 1. 两数之和
difficulty: easy
topic: hash-map
stage: 2
lapses: 1
last_score: 3
last_review: 2026-11-25
next_review: 2026-12-02
created: 2026-11-20
---

## 我的思路

先排序再双指针，但忘了返回的是原数组下标，排序后下标丢失。

## 卡点

没识别出「查找补数」本质是哈希表的一次遍历；把「找两个数」误当成「有序数组」题。

## 正确思路

遍历数组，对每个 `nums[i]` 查 `target - nums[i]` 是否已在哈希表中；不存在则把 `nums[i]` 与下标存入。关键观察：只需要一次遍历，因为答案的两个数在遍历过程中必然一先一后出现。

## 复杂度

时间 O(n)，空间 O(n)。

## 边界用例

- 数组只有两个元素且正好等于 target；
- 存在重复元素（如 `[3,3]`, target 6）；
- 负数与 target 为 0；
- 答案在数组末尾。

## 可复用模板

```python
def two_sum(nums, target):
    seen = {}
    for i, x in enumerate(nums):
        if target - x in seen:
            return [seen[target - x], i]
        seen[x] = i
    return []
```

## 相似题

- 167. 两数之和 II（有序数组，双指针，迁移点：为什么有序后可以省掉哈希表）；
- 15. 三数之和（迁移点：排序 + 双指针 + 去重）。
