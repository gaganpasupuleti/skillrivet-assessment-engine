package com.store.managementapplication.config;

import com.store.managementapplication.entities.*;
import com.store.managementapplication.repositories.*;
import lombok.RequiredArgsConstructor;
import org.springframework.boot.CommandLineRunner;
import org.springframework.context.annotation.Profile;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Component;
import org.springframework.transaction.annotation.Transactional;

import java.util.Calendar;
import java.util.Date;
import java.util.GregorianCalendar;
import java.util.List;

@Component
@Profile("dev")
@RequiredArgsConstructor
public class RetailFlowDataLoader implements CommandLineRunner {

    private final UserRepository userRepository;
    private final StoreRepository storeRepository;
    private final CategoryRepository categoryRepository;
    private final ItemRepository itemRepository;
    private final StoreInventoryRepository storeInventoryRepository;
    private final PurchaseOrderRepository purchaseOrderRepository;
    private final PurchaseOrderLineItemRepository purchaseOrderLineItemRepository;
    private final PasswordEncoder passwordEncoder;

    @Override
    @Transactional
    public void run(String... args) {
        if (userRepository.count() > 0) {
            return;
        }

        User admin = User.builder()
                .firstname("Molly")
                .lastname("Brown")
                .email("admin@example.com")
                .password(passwordEncoder.encode("adminPassword"))
                .role(Role.RoleType.ADMIN)
                .build();
        User manager = User.builder()
                .firstname("Tom")
                .lastname("Reyes")
                .email("manager@retailflow.demo")
                .password(passwordEncoder.encode("managerPassword"))
                .role(Role.RoleType.MANAGER)
                .build();
        User staff = User.builder()
                .firstname("Jane")
                .lastname("Cole")
                .email("staff@retailflow.demo")
                .password(passwordEncoder.encode("staffPassword"))
                .role(Role.RoleType.STAFF)
                .build();
        userRepository.saveAll(List.of(admin, manager, staff));

        Date opened = new GregorianCalendar(2023, Calendar.JANUARY, 15).getTime();
        Store aurora = store("Aurora Outfitters", "Seattle, WA", "orders@aurora-outfitters.demo", "Flagship", opened);
        Store cedar = store("Cedar Home Goods", "Portland, OR", "buying@cedar-home.demo", "Home", opened);
        Store harbor = store("Harbor Market Co.", "Boston, MA", "procurement@harbor-market.demo", "Urban", opened);
        storeRepository.saveAll(List.of(aurora, cedar, harbor));

        manager.addManagedStore(aurora);
        manager.addManagedStore(cedar);
        staff.addManagedStore(harbor);
        userRepository.saveAll(List.of(manager, staff));

        ItemCategory apparel = category("Apparel", "Northline Textiles");
        ItemCategory home = category("Home & Living", "Summit Furnishings");
        ItemCategory outdoor = category("Outdoor", "TrailPeak Supply Co.");
        categoryRepository.saveAll(List.of(apparel, home, outdoor));

        Item fleece = item("Coastal Fleece Jacket", "Water-resistant midweight fleece", apparel, 89.99, 120, 120);
        Item mug = item("Artisan Ceramic Mug", "16oz hand-glazed mug", home, 24.50, 200, 200);
        Item lantern = item("Camp Lantern Pro", "USB-rechargeable 400lm lantern", outdoor, 45.00, 80, 80);
        Item tote = item("Canvas Market Tote", "Organic cotton reusable tote", apparel, 18.00, 150, 150);
        itemRepository.saveAll(List.of(fleece, mug, lantern, tote));

        storeInventoryRepository.saveAll(List.of(
                inventory(aurora, fleece, 42, "IN_STOCK"),
                inventory(aurora, tote, 65, "IN_STOCK"),
                inventory(cedar, mug, 88, "IN_STOCK"),
                inventory(cedar, lantern, 12, "LOW_STOCK"),
                inventory(harbor, fleece, 25, "IN_STOCK"),
                inventory(harbor, mug, 30, "IN_STOCK")
        ));

        PurchaseOrder po1 = PurchaseOrder.builder().status("FULFILLED").store(aurora).build();
        PurchaseOrder po2 = PurchaseOrder.builder().status("PENDING").store(cedar).build();
        PurchaseOrder po3 = PurchaseOrder.builder().status("PROCESSING").store(harbor).build();
        purchaseOrderRepository.saveAll(List.of(po1, po2, po3));

        purchaseOrderLineItemRepository.saveAll(List.of(
                new PurchaseOrderLineItem(fleece, 15, po1),
                new PurchaseOrderLineItem(tote, 40, po1),
                new PurchaseOrderLineItem(mug, 25, po2),
                new PurchaseOrderLineItem(lantern, 8, po3)
        ));
    }

    private static Store store(String name, String location, String contact, String type, Date opened) {
        return Store.builder()
                .name(name)
                .location(location)
                .contactInformation(contact)
                .storeType(type)
                .openingDate(opened)
                .build();
    }

    private static ItemCategory category(String name, String supplier) {
        return ItemCategory.builder().name(name).supplier(supplier).build();
    }

    private static Item item(String name, String description, ItemCategory category, double price, int initial, int qty) {
        return Item.builder()
                .name(name)
                .description(description)
                .category(category)
                .price(price)
                .initialQuantity(initial)
                .quantity(qty)
                .build();
    }

    private static StoreInventory inventory(Store store, Item item, int quantity, String status) {
        return new StoreInventory(store, item, quantity, status);
    }
}