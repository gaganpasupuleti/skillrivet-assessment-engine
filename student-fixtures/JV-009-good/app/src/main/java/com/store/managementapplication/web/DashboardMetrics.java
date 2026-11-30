package com.store.managementapplication.web;

import lombok.Builder;
import lombok.Value;

import java.util.List;
import java.util.Map;

@Value
@Builder
public class DashboardMetrics {
    long productCount;
    long categoryCount;
    long customerCount;
    long supplierCount;
    long orderCount;
    long inventoryLineCount;
    long lowStockCount;
    double catalogValue;
    Map<String, Long> ordersByStatus;
    List<LowStockRow> lowStockItems;

    @Value
    @Builder
    public static class LowStockRow {
        String storeName;
        String itemName;
        int quantity;
        String status;
    }
}