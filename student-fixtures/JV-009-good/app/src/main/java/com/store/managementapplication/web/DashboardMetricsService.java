package com.store.managementapplication.web;

import com.store.managementapplication.entities.PurchaseOrder;
import com.store.managementapplication.entities.StoreInventory;
import com.store.managementapplication.repositories.*;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Service
@RequiredArgsConstructor
public class DashboardMetricsService {

    private static final int LOW_STOCK_THRESHOLD = 20;

    private final ItemRepository itemRepository;
    private final CategoryRepository categoryRepository;
    private final StoreRepository storeRepository;
    private final PurchaseOrderRepository purchaseOrderRepository;
    private final StoreInventoryRepository storeInventoryRepository;

    @Transactional(readOnly = true)
    public DashboardMetrics compute() {
        var orders = purchaseOrderRepository.findAll();
        Map<String, Long> ordersByStatus = orders.stream()
                .collect(Collectors.groupingBy(PurchaseOrder::getStatus, Collectors.counting()));

        List<StoreInventory> inventories = storeInventoryRepository.findAll();
        List<DashboardMetrics.LowStockRow> lowStock = inventories.stream()
                .filter(inv -> inv.getQuantity() < LOW_STOCK_THRESHOLD)
                .sorted(Comparator.comparingInt(StoreInventory::getQuantity))
                .map(inv -> DashboardMetrics.LowStockRow.builder()
                        .storeName(inv.getStore().getName())
                        .itemName(inv.getItem().getName())
                        .quantity(inv.getQuantity())
                        .status(inv.getStatus())
                        .build())
                .toList();

        double catalogValue = itemRepository.findAll().stream()
                .mapToDouble(item -> item.getPrice() * item.getQuantity())
                .sum();

        long supplierCount = categoryRepository.findAll().stream()
                .map(cat -> cat.getSupplier())
                .distinct()
                .count();

        return DashboardMetrics.builder()
                .productCount(itemRepository.count())
                .categoryCount(categoryRepository.count())
                .customerCount(storeRepository.count())
                .supplierCount(supplierCount)
                .orderCount(purchaseOrderRepository.count())
                .inventoryLineCount(storeInventoryRepository.count())
                .lowStockCount(lowStock.size())
                .catalogValue(catalogValue)
                .ordersByStatus(ordersByStatus)
                .lowStockItems(lowStock)
                .build();
    }
}