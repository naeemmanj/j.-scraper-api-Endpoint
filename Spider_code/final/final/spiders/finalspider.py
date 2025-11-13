import scrapy
import json
import os
import sys
import django
from asgiref.sync import sync_to_async 

sys.path.append(r"C:\Users\Manj\Desktop\project\Backend")  
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "Backend.settings")
django.setup()

from products.models import Product 


class JunaidSpider(scrapy.Spider):
    name = "junaid"
    allowed_domains = ["junaidjamshed.com"]
    start_urls = ["https://www.junaidjamshed.com/"]

    custom_settings = {
        "DEFAULT_REQUEST_HEADERS": {
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/120.0.0.0 Safari/537.36"
            ),
            "Cookie": (
                "_fbp=fb.1.1758727224923.77096844439702838; "
                "_gcl_aw=GCL.1758727226.Cj0KCQjwrc7GBhCfARIsAHGcW5U4QEl6sKTwFV5a439ba61VzRyus5ck4wg-66W4LOqfHWZmnIMRcFEaAr4cEALw_wcB; "
                "_gcl_au=1.1.502054866.1758727226; "
                "countrycurrency=PKR; PHPSESSID=f78feb234f2798746bb310960bf35838; form_key=6by32E3AYy2WJ52Z;"
            ),
        },
        "USER_AGENT": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        ),
        "ROBOTSTXT_OBEY": True,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 5,
        "DOWNLOAD_DELAY": 1,
    }

    cookies = {"countrycurrency": "PKR"}

    def start_requests(self):
        for url in self.start_urls:
            yield scrapy.Request(url, cookies=self.cookies, callback=self.parse)

    def parse(self, response):
        categories = response.css("li.level0 > a::attr(href)").getall()
        for link in categories:
            yield scrapy.Request(response.urljoin(link), cookies=self.cookies, callback=self.parse_category)

    def parse_category(self, response):
        subcategories = response.css("li.level1 > a::attr(href)").getall()
        for link in subcategories:
            yield scrapy.Request(response.urljoin(link), cookies=self.cookies, callback=self.parse_category)

        products = response.css("a.product-item-link::attr(href)").getall()
        for link in products:
            yield scrapy.Request(response.urljoin(link), cookies=self.cookies, callback=self.parse_product)

        next_page = response.css("a.action.next::attr(href)").get()
        if next_page:
            yield scrapy.Request(response.urljoin(next_page), cookies=self.cookies, callback=self.parse_category)

    async def parse_product(self, response):
        name = response.css("div.product-info-main h1.page-title span.base::text").get()
        sku = response.css("div.product-info-stock-sku div.product.attribute.sku .value::text").get()
        price = response.css("div.product-info-price span.price-wrapper span.price::text").get()
        old_price = response.css("div.product-info-price span.old-price span.price::text").get()
        stock_status = response.css("div.product-info-stock-sku div.stock span::text").get()

        image_urls = response.css("div.MagicToolboxContainer img::attr(src)").getall()
        highres_images = response.css("div.MagicToolboxContainer a.MagicZoom::attr(href)").getall()
        all_images = list(set(image_urls + highres_images))

        attributes = {}
        for row in response.css("table#product-attribute-specs-table tbody tr"):
            key = row.css("th.col.label::text").get()
            value = row.css("td.col.data::text").get()
            if key and value:
                attributes[key.strip()] = value.strip()

        sizes = []
        script_text = response.xpath('//script[contains(text(), "jsonConfig")]/text()').get()
        if script_text:
            try:
                data = json.loads(script_text)
                for attr_id, attr_data in (
                    data.get("[data-role=swatch-options]", {})
                    .get("Magento_Swatches/js/swatch-renderer", {})
                    .get("jsonConfig", {})
                    .get("attributes", {})
                    .items()
                ):
                    if attr_data.get("label", "").lower() == "size":
                        sizes = [opt["label"] for opt in attr_data.get("options", [])]
                        break
            except Exception as e:
                self.logger.warning(f"Error parsing sizes JSON: {e}")

        if name and sku:
            await self.save_to_django({
                "name": name,
                "sku": sku,
                "price": price,
                "old_price": old_price,
                "stock_status": stock_status,
                "sizes": sizes,
                "attributes": attributes,
                "images": all_images,
                "url": response.url,
            })

        yield {"name": name, "sku": sku, "price": price, "url": response.url}

    # ✅ Safe ORM function
    @sync_to_async
    def save_to_django(self, data):
        product, created = Product.objects.get_or_create(
            sku=data["sku"],
            defaults=data
        )
        if not created:
            for key, value in data.items():
                setattr(product, key, value)
            product.save()
            print(f"🔄 Updated: {data['name']}")
        else:
            print(f"✅ Added: {data['name']}")
