package com.store.managementapplication;

import com.store.managementapplication.auth.AuthenticationRequest;
import com.store.managementapplication.auth.AuthenticationResponse;
import com.store.managementapplication.entities.*;
import com.store.managementapplication.repositories.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.boot.test.web.client.TestRestTemplate;
import org.springframework.boot.test.web.server.LocalServerPort;
import org.springframework.http.*;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.test.context.ActiveProfiles;

import java.util.Calendar;
import java.util.GregorianCalendar;
import java.util.List;

import static org.assertj.core.api.Assertions.assertThat;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@ActiveProfiles("test")
class OrderInventoryWorkflowIntegrationTest {

    @LocalServerPort
    private int port;

    @Autowired
    private TestRestTemplate restTemplate;

    @Autowired
    private UserRepository userRepository;

    @Autowired
    private StoreRepository storeRepository;

    @Autowired
    private CategoryRepository categoryRepository;

    @Autowired
    private ItemRepository itemRepository;

    @Autowired
    private PurchaseOrderRepository purchaseOrderRepository;

    @Autowired
    private PurchaseOrderLineItemRepository purchaseOrderLineItemRepository;

    @Autowired
    private StoreInventoryRepository storeInventoryRepository;

    @Autowired
    private PasswordEncoder passwordEncoder;

    private Store store;
    private Item item;
    private Long orderId;
    private String jwtToken;

    @BeforeEach
    void seed() {
        purchaseOrderLineItemRepository.deleteAll();
        purchaseOrderRepository.deleteAll();
        storeInventoryRepository.deleteAll();
        itemRepository.deleteAll();
        categoryRepository.deleteAll();
        storeRepository.deleteAll();
        userRepository.deleteAll();

        userRepository.save(User.builder()
                .firstname("Test")
                .lastname("Admin")
                .email("admin@example.com")
                .password(passwordEncoder.encode("adminPassword"))
                .role(Role.RoleType.ADMIN)
                .build());

        store = storeRepository.save(Store.builder()
                .name("Test Retail Partner")
                .location("Austin, TX")
                .contactInformation("buyer@test.demo")
                .storeType("Pilot")
                .openingDate(new GregorianCalendar(2024, Calendar.MARCH, 1).getTime())
                .build());

        ItemCategory category = categoryRepository.save(ItemCategory.builder()
                .name("Accessories")
                .supplier("Pilot Supply LLC")
                .build());

        item = itemRepository.save(Item.builder()
                .name("RF Test Widget")
                .description("Integration test SKU")
                .category(category)
                .price(12.50)
                .initialQuantity(50)
                .quantity(50)
                .build());

        PurchaseOrder order = purchaseOrderRepository.save(PurchaseOrder.builder()
                .status("DRAFT")
                .store(store)
                .build());
        orderId = order.getId();

        jwtToken = obtainAccessToken();
    }

    private String obtainAccessToken() {
        ResponseEntity<AuthenticationResponse> response = restTemplate.postForEntity(
                url("/api/v1/auth/authenticate"),
                new AuthenticationRequest("admin@example.com", "adminPassword"),
                AuthenticationResponse.class);
        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(response.getBody()).isNotNull();
        return response.getBody().getToken();
    }

    private HttpEntity<Void> authEntity() {
        HttpHeaders headers = new HttpHeaders();
        headers.setBearerAuth(jwtToken);
        return new HttpEntity<>(headers);
    }

    private String url(String path) {
        return "http://127.0.0.1:" + port + path;
    }

    @Test
    void orderLineItemThenInventoryRestock() {
        ResponseEntity<String> lineItemResponse = restTemplate.exchange(
                url("/api/v1/orders/addItem/" + orderId + "/" + item.getId() + "/10"),
                HttpMethod.PUT,
                authEntity(),
                String.class);
        assertThat(lineItemResponse.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(purchaseOrderLineItemRepository.findAll()).hasSize(1);

        ResponseEntity<String> inventoryResponse = restTemplate.exchange(
                url("/api/v1/inventories/" + store.getId() + "/" + item.getId() + "/15"),
                HttpMethod.PUT,
                authEntity(),
                String.class);
        assertThat(inventoryResponse.getStatusCode()).isEqualTo(HttpStatus.OK);

        List<StoreInventory> inventories = storeInventoryRepository.findAll();
        assertThat(inventories).hasSize(1);
        assertThat(inventories.get(0).getQuantity()).isEqualTo(15);
    }

    @Test
    void createOrderViaApi() {
        PurchaseOrder payload = PurchaseOrder.builder()
                .status("SUBMITTED")
                .store(store)
                .build();

        HttpHeaders headers = new HttpHeaders();
        headers.setBearerAuth(jwtToken);
        headers.setContentType(MediaType.APPLICATION_JSON);
        HttpEntity<PurchaseOrder> entity = new HttpEntity<>(payload, headers);

        ResponseEntity<String> response = restTemplate.exchange(
                url("/api/v1/orders/create"),
                HttpMethod.POST,
                entity,
                String.class);

        assertThat(response.getStatusCode()).isEqualTo(HttpStatus.OK);
        assertThat(purchaseOrderRepository.findAll().stream().anyMatch(o -> "SUBMITTED".equals(o.getStatus()))).isTrue();
    }
}