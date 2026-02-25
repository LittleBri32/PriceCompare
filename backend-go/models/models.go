package models

import (
	"time"
)

// Retailer corresponds to the 'retailers' table
type Retailer struct {
	ID        uint      `gorm:"primaryKey" json:"id"`
	Name      string    `gorm:"uniqueIndex;not null;size:50" json:"name"`
	URL       string    `gorm:"size:255" json:"url"`
	Active    bool      `gorm:"default:true" json:"active"`
	CreatedAt time.Time `gorm:"autoCreateTime" json:"created_at"`
	
	// Relationships
	Prices    []Price   `gorm:"foreignKey:RetailerID" json:"prices,omitempty"`
}

// Product corresponds to the 'products' table
type Product struct {
	ID            uint      `gorm:"primaryKey" json:"id"`
	Category      string    `gorm:"index;size:50;not null" json:"category"`
	ModelName     string    `gorm:"index;size:100;not null;column:model" json:"model"`
	Capacity      string    `gorm:"size:20;not null" json:"capacity"`
	OfficialPrice int       `gorm:"not null" json:"official_price"`
	CreatedAt     time.Time `gorm:"autoCreateTime" json:"created_at"`

	// Relationships
	Prices        []Price   `gorm:"foreignKey:ProductID" json:"prices,omitempty"`
}

// Price corresponds to the 'prices' table
type Price struct {
	ID                  uint      `gorm:"primaryKey" json:"id"`
	ProductID           uint      `gorm:"not null;index" json:"product_id"`
	RetailerID          uint      `gorm:"not null;index" json:"retailer_id"`
	Price               int       `gorm:"not null" json:"price"`
	StockStatus         string    `gorm:"size:20" json:"stock_status"`
	ProductURL          string    `gorm:"size:500" json:"product_url"`
	HasCoupon           bool      `gorm:"default:false" json:"has_coupon"`
	CashbackNote        string    `gorm:"size:255" json:"cashback_note"`
	IncludesAccessories bool      `gorm:"default:false" json:"includes_accessories"`
	ScrapedAt           time.Time `gorm:"index;autoCreateTime" json:"scraped_at"`

	// Relationships
	Product  Product  `gorm:"foreignKey:ProductID" json:"product,omitempty"`
	Retailer Retailer `gorm:"foreignKey:RetailerID" json:"retailer,omitempty"`
}
