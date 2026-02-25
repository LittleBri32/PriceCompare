package main

import (
	"context"
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"os"
	"strconv"
	"strings"
	"time"

	"github.com/brianyin/pricecompare-go/models"
	"github.com/redis/go-redis/v9"
	"gorm.io/driver/postgres"
	"gorm.io/gorm"
)

var db *gorm.DB
var rdb *redis.Client

// Response Structs matching Frontend Types
type RetailerPrice struct {
	RetailerName       string    `json:"retailer_name"`
	Price              int       `json:"price"`
	StockStatus        string    `json:"stock_status"`
	ProductURL         string    `json:"product_url"`
	HasCoupon          bool      `json:"has_coupon"`
	CashbackNote       string    `json:"cashback_note"`
	IncludesAccessories bool      `json:"includes_accessories"`
	ScrapedAt          time.Time `json:"scraped_at"`
}

type ProductPriceComparison struct {
	Product        models.Product   `json:"product"`
	Prices         []RetailerPrice  `json:"prices"`
	LowestPrice    int              `json:"lowest_price"`
	LowestRetailer string           `json:"lowest_retailer"`
}

func initDB() {
	dsn := fmt.Sprintf("host=%s user=%s password=%s dbname=%s port=%s sslmode=disable TimeZone=Asia/Taipei",
		os.Getenv("POSTGRES_HOST"),
		os.Getenv("POSTGRES_USER"),
		os.Getenv("POSTGRES_PASSWORD"),
		os.Getenv("POSTGRES_DB"),
		os.Getenv("POSTGRES_PORT"),
	)

	var err error
	db, err = gorm.Open(postgres.Open(dsn), &gorm.Config{})
	if err != nil {
		log.Printf("Failed to connect to database: %v", err)
	} else {
		log.Println("Database connection established")
		// Optional: AutoMigrate to ensure schema consistency
		// db.AutoMigrate(&models.Product{}, &models.Retailer{}, &models.Price{})
	}
}

func initRedis() {
	addr := fmt.Sprintf("%s:%s", os.Getenv("REDIS_HOST"), os.Getenv("REDIS_PORT"))
	rdb = redis.NewClient(&redis.Options{
		Addr: addr,
	})

	ctx := context.Background()
	if err := rdb.Ping(ctx).Err(); err != nil {
		log.Printf("Failed to connect to Redis: %v", err)
	} else {
		log.Println("Redis connection established")
	}
}

func main() {
	port := "8080"
	fmt.Printf("Starting Go Server on port %s...\n", port)

	// Initialize Database Connection
	initDB()
	// Initialize Redis Connection
	initRedis()

	// Retailers API
	http.HandleFunc("/api/retailers", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Content-Type", "application/json")

		if r.Method != http.MethodGet {
			http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
			return
		}

		var retailers []models.Retailer
		if err := db.Find(&retailers).Error; err != nil {
			log.Printf("Error fetching retailers: %v", err)
			http.Error(w, "Internal Server Error", http.StatusInternalServerError)
			return
		}

		json.NewEncoder(w).Encode(retailers)
	})

	// Products API — GET (list), POST (create), DELETE (by ID)
	http.HandleFunc("/api/products/", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, DELETE, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
		w.Header().Set("Content-Type", "application/json")

		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusOK)
			return
		}

		// Check if path has an ID suffix: /api/products/123
		pathSuffix := strings.TrimPrefix(r.URL.Path, "/api/products/")

		if pathSuffix != "" && r.Method == http.MethodDelete {
			// DELETE /api/products/{id}
			id, err := strconv.Atoi(pathSuffix)
			if err != nil {
				http.Error(w, "Invalid product ID", http.StatusBadRequest)
				return
			}

			var product models.Product
			if err := db.First(&product, id).Error; err != nil {
				json.NewEncoder(w).Encode(map[string]interface{}{
					"success": false, "message": "Product not found",
				})
				return
			}

			db.Delete(&product)
			log.Printf("Deleted product: %s %s", product.ModelName, product.Capacity)
			json.NewEncoder(w).Encode(map[string]interface{}{
				"success": true,
				"message": fmt.Sprintf("Product %s %s deleted successfully", product.ModelName, product.Capacity),
			})
			return
		}

		if r.Method == http.MethodPost {
			// POST /api/products
			type ProductCreate struct {
				Category      string `json:"category"`
				Model         string `json:"model"`
				Capacity      string `json:"capacity"`
				OfficialPrice int    `json:"official_price"`
			}
			var req ProductCreate
			if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
				http.Error(w, "Invalid request body", http.StatusBadRequest)
				return
			}

			// Check duplicate
			var existing models.Product
			if err := db.Where("category = ? AND model = ? AND capacity = ?",
				req.Category, req.Model, req.Capacity).First(&existing).Error; err == nil {
				w.WriteHeader(http.StatusBadRequest)
				json.NewEncoder(w).Encode(map[string]interface{}{
					"detail": fmt.Sprintf("Product %s %s already exists", req.Model, req.Capacity),
				})
				return
			}

			product := models.Product{
				Category:      req.Category,
				ModelName:     req.Model,
				Capacity:      req.Capacity,
				OfficialPrice: req.OfficialPrice,
			}
			if err := db.Create(&product).Error; err != nil {
				http.Error(w, "Failed to create product", http.StatusInternalServerError)
				return
			}

			log.Printf("Created product: %s %s", product.ModelName, product.Capacity)
			w.WriteHeader(http.StatusCreated)
			json.NewEncoder(w).Encode(product)
			return
		}

		// GET /api/products
		if r.Method == http.MethodGet {
			var products []models.Product
			if err := db.Find(&products).Error; err != nil {
				log.Printf("Error fetching products: %v", err)
				http.Error(w, "Internal Server Error", http.StatusInternalServerError)
				return
			}
			json.NewEncoder(w).Encode(products)
			return
		}

		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
	})

	// Also handle /api/products without trailing slash
	http.HandleFunc("/api/products", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
		w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
		w.Header().Set("Content-Type", "application/json")

		if r.Method == http.MethodOptions {
			w.WriteHeader(http.StatusOK)
			return
		}

		if r.Method == http.MethodGet {
			var products []models.Product
			if err := db.Find(&products).Error; err != nil {
				log.Printf("Error fetching products: %v", err)
				http.Error(w, "Internal Server Error", http.StatusInternalServerError)
				return
			}
			json.NewEncoder(w).Encode(products)
			return
		}

		if r.Method == http.MethodPost {
			type ProductCreate struct {
				Category      string `json:"category"`
				Model         string `json:"model"`
				Capacity      string `json:"capacity"`
				OfficialPrice int    `json:"official_price"`
			}
			var req ProductCreate
			if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
				http.Error(w, "Invalid request body", http.StatusBadRequest)
				return
			}

			var existing models.Product
			if err := db.Where("category = ? AND model = ? AND capacity = ?",
				req.Category, req.Model, req.Capacity).First(&existing).Error; err == nil {
				w.WriteHeader(http.StatusBadRequest)
				json.NewEncoder(w).Encode(map[string]interface{}{
					"detail": fmt.Sprintf("Product %s %s already exists", req.Model, req.Capacity),
				})
				return
			}

			product := models.Product{
				Category:      req.Category,
				ModelName:     req.Model,
				Capacity:      req.Capacity,
				OfficialPrice: req.OfficialPrice,
			}
			if err := db.Create(&product).Error; err != nil {
				http.Error(w, "Failed to create product", http.StatusInternalServerError)
				return
			}

			log.Printf("Created product: %s %s", product.ModelName, product.Capacity)
			w.WriteHeader(http.StatusCreated)
			json.NewEncoder(w).Encode(product)
			return
		}

		http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
	})

    // Latest Prices Comparison API (Matching Frontend Requirement)
	http.HandleFunc("/api/prices/latest", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Content-Type", "application/json")

		if r.Method != http.MethodGet {
			http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
			return
		}

		var products []models.Product
        // Preload Prices AND Retailer to get names
		if err := db.Preload("Prices", func(db *gorm.DB) *gorm.DB {
			return db.Order("scraped_at DESC")
		}).Preload("Prices.Retailer").Find(&products).Error; err != nil {
			log.Printf("Error fetching prices: %v", err)
			http.Error(w, "Internal Server Error", http.StatusInternalServerError)
			return
		}

		var response []ProductPriceComparison

		for i := range products {
			var retailerPrices []RetailerPrice
			var minPrice int = 99999999
			var minRetailer string

			// Filter latest per retailer
			seenRetailers := make(map[uint]bool)
			for _, price := range products[i].Prices {
				if !seenRetailers[price.RetailerID] {
					seenRetailers[price.RetailerID] = true

					rp := RetailerPrice{
						RetailerName:       price.Retailer.Name,
						Price:              price.Price,
						StockStatus:        price.StockStatus,
						ProductURL:         price.ProductURL,
						HasCoupon:          price.HasCoupon,
						CashbackNote:       price.CashbackNote,
						IncludesAccessories: price.IncludesAccessories,
						ScrapedAt:          price.ScrapedAt,
					}
					retailerPrices = append(retailerPrices, rp)

					if price.Price > 0 && price.Price < minPrice {
						minPrice = price.Price
						minRetailer = price.Retailer.Name
					}
				}
			}

			if minPrice == 99999999 {
				minPrice = 0
				minRetailer = ""
			}

            // Clear Prices in Product struct to avoid double sending data
            products[i].Prices = nil

			response = append(response, ProductPriceComparison{
				Product:        products[i],
				Prices:         retailerPrices,
				LowestPrice:    minPrice,
				LowestRetailer: minRetailer,
			})
		}

		if err := json.NewEncoder(w).Encode(response); err != nil {
			log.Printf("Error encoding response: %v", err)
			http.Error(w, "Internal Server Error", http.StatusInternalServerError)
		}
	})

	// Scrape API (Redis Producer) - Updated Path
	http.HandleFunc("/api/prices/scrape", func(w http.ResponseWriter, r *http.Request) {
		// Set CORS headers
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Content-Type", "application/json")
		
		// Handle Preflight OPTIONS request
		if r.Method == http.MethodOptions {
			w.Header().Set("Access-Control-Allow-Methods", "POST, OPTIONS")
			w.Header().Set("Access-Control-Allow-Headers", "Content-Type")
			w.WriteHeader(http.StatusOK)
			return
		}

		if r.Method != http.MethodPost {
			http.Error(w, "Method not allowed", http.StatusMethodNotAllowed)
			return
		}

		// Parse Request
		type ScrapeRequest struct {
			ProductIDs  []uint `json:"product_ids"`
			RetailerIDs []uint `json:"retailer_ids"`
		}
		var req ScrapeRequest
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil {
			// If body is empty, treat as empty list (scrape all)
			if err.Error() != "EOF" {
				http.Error(w, "Invalid request body", http.StatusBadRequest)
				return
			}
		}

		ctx := context.Background()
		tasksPushed := 0

		// If no specific IDs provided, scrape all active products
		var targetProductIDs []uint
		if len(req.ProductIDs) > 0 {
			targetProductIDs = req.ProductIDs
		} else {
			var allProducts []models.Product
			db.Select("id").Find(&allProducts)
			for _, p := range allProducts {
				targetProductIDs = append(targetProductIDs, p.ID)
			}
		}

		// Push tasks to Redis "scrape_queue" with retailer_ids
		for _, pid := range targetProductIDs {
			task := map[string]interface{}{
				"product_id": pid,
				"retry":      0,
			}
			if len(req.RetailerIDs) > 0 {
				task["retailer_ids"] = req.RetailerIDs
			}
			taskJSON, _ := json.Marshal(task)

			if err := rdb.LPush(ctx, "scrape_queue", taskJSON).Err(); err != nil {
				log.Printf("Failed to push task for product %d: %v", pid, err)
			} else {
				tasksPushed++
			}
		}

		json.NewEncoder(w).Encode(map[string]interface{}{
			"success":      true,
			"tasks_queued": tasksPushed,
			"message":      fmt.Sprintf("Successfully queued %d scraping tasks", tasksPushed),
		})
	})

    // Scrape Status API (Mock for frontend compatibility)
	http.HandleFunc("/api/prices/scrape/status", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Content-Type", "application/json")
        
		json.NewEncoder(w).Encode(map[string]interface{}{
			"is_running": false,
			"message":    "Idle",
			"progress":   0,
            "scraped":    0,
            "total":      0,
		})
	})

	// Summary API (Basic Implementation)
	http.HandleFunc("/api/reports/summary", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Access-Control-Allow-Origin", "*")
		w.Header().Set("Content-Type", "application/json")
        
        var productCount int64
        db.Model(&models.Product{}).Count(&productCount)
        
        var retailerCount int64
        db.Model(&models.Retailer{}).Count(&retailerCount)

		json.NewEncoder(w).Encode(map[string]interface{}{
			"total_products":       productCount,
			"total_retailers":      retailerCount,
			"latest_scrape":        time.Now().Format(time.RFC3339),
			"average_discount_percentage": 0,
            "products_with_prices": 0,
		})
	})

	http.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		fmt.Fprintf(w, "Hello from Go Backend! (Scheme B: Hybrid Architecture)")
	})

	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		status := "OK"
		dbStatus := "Connected"
		redisStatus := "Connected"

		if db == nil {
			dbStatus = "Disconnected"
			status = "Error"
			w.WriteHeader(http.StatusInternalServerError)
		} else {
			sqlDB, err := db.DB()
			if err != nil || sqlDB.Ping() != nil {
				dbStatus = "Ping Failed"
				status = "Error"
				w.WriteHeader(http.StatusInternalServerError)
			}
		}

		if rdb == nil {
			redisStatus = "Disconnected"
			status = "Error"
		} else {
			if rdb.Ping(context.Background()).Err() != nil {
				redisStatus = "Ping Failed"
				status = "Error"
			}
		}
		
		if status == "Error" {
			w.WriteHeader(http.StatusInternalServerError)
		} else {
			w.WriteHeader(http.StatusOK)
		}

		w.Header().Set("Content-Type", "text/plain")
		fmt.Fprintf(w, "Status: %s\nDB: %s\nRedis: %s", status, dbStatus, redisStatus)
	})

	err := http.ListenAndServe(":"+port, nil)
	if err != nil {
		fmt.Printf("Error starting server: %s\n", err)
		os.Exit(1)
	}
}
