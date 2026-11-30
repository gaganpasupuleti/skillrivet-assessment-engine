package com.store.managementapplication.web;

import com.store.managementapplication.entities.*;
import com.store.managementapplication.repositories.CategoryRepository;
import com.store.managementapplication.repositories.ItemRepository;
import com.store.managementapplication.repositories.PurchaseOrderRepository;
import com.store.managementapplication.repositories.StoreRepository;
import com.store.managementapplication.services.StoreInventoryService;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Controller;
import org.springframework.ui.Model;
import org.springframework.web.bind.annotation.GetMapping;

import java.util.Comparator;
import java.util.List;
import java.util.Map;
import java.util.stream.Collectors;

@Controller
@RequiredArgsConstructor
public class RetailWebController {

    private final DashboardMetricsService dashboardMetricsService;
    private final ItemRepository itemRepository;
    private final CategoryRepository categoryRepository;
    private final StoreRepository storeRepository;
    private final PurchaseOrderRepository purchaseOrderRepository;
    private final StoreInventoryService storeInventoryService;

    @Value("${spring.datasource.url:}")
    private String datasourceUrl;

    @Value("${spring.profiles.active:dev}")
    private String activeProfile;

    @GetMapping({"/", "/dashboard"})
    public String dashboard(Model model) {
        model.addAttribute("metrics", dashboardMetricsService.compute());
        model.addAttribute("pageTitle", "Dashboard");
        return "dashboard";
    }

    @GetMapping("/products")
    public String products(Model model) {
        model.addAttribute("items", itemRepository.findAll());
        model.addAttribute("pageTitle", "Products");
        return "products/list";
    }

    @GetMapping("/categories")
    public String categories(Model model) {
        model.addAttribute("categories", categoryRepository.findAll());
        model.addAttribute("pageTitle", "Categories");
        return "categories/list";
    }

    @GetMapping("/customers")
    public String customers(Model model) {
        model.addAttribute("stores", storeRepository.findAll());
        model.addAttribute("pageTitle", "Customers");
        return "customers/list";
    }

    @GetMapping("/suppliers")
    public String suppliers(Model model) {
        Map<String, List<ItemCategory>> bySupplier = categoryRepository.findAll().stream()
                .collect(Collectors.groupingBy(ItemCategory::getSupplier));
        model.addAttribute("supplierMap", bySupplier);
        model.addAttribute("pageTitle", "Suppliers");
        return "suppliers/list";
    }

    @GetMapping("/orders")
    public String orders(Model model) {
        List<PurchaseOrder> orders = purchaseOrderRepository.findAll().stream()
                .sorted(Comparator.comparing(PurchaseOrder::getId).reversed())
                .toList();
        model.addAttribute("orders", orders);
        model.addAttribute("pageTitle", "Sales Orders");
        return "orders/list";
    }

    @GetMapping("/reports")
    public String reports(Model model) {
        DashboardMetrics metrics = dashboardMetricsService.compute();
        model.addAttribute("metrics", metrics);
        model.addAttribute("inventories", storeInventoryService.getAllInventories());
        model.addAttribute("pageTitle", "Reports");
        return "reports/index";
    }

    @GetMapping("/settings")
    public String settings(Model model) {
        model.addAttribute("activeProfile", activeProfile);
        model.addAttribute("datasourceUrl", datasourceUrl);
        model.addAttribute("appName", "RetailFlow");
        model.addAttribute("pageTitle", "Settings");
        return "settings/index";
    }
}