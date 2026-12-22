import scrapy
import sys
from urllib.parse import urljoin

from ...items import CategoryItem


class CategoriesSpider(scrapy.Spider):

    name = "beautydiary_cat"

    allowed_domains = ["beautydiary.shop"]
    start_urls = ["https://www.beautydiary.shop/"]

    # ------------------------------------------------------
    # SITE DETAILS
    # ------------------------------------------------------

    site_code = "BEAUTYMM"
    category_table = f"{site_code}_Categories"
    root_name = "Beauty Diary"
    root_url = "https://www.beautydiary.shop/"

    # Root database ID (change if your database generates another ID)
    root_id = 1

    # ------------------------------------------------------
    # PARSE
    # ------------------------------------------------------

    def parse(self, response):

        print()
        print("############################################")
        print("BEAUTY DIARY CATEGORY SPIDER")
        print("############################################")
        print("STATUS:", response.status)
        print("URL:", response.url)
        print()

        # ==================================================
        # ROOT CATEGORY - LEVEL 0
        # ==================================================

        print("INSERTING ROOT CATEGORY:", self.root_name)

        yield CategoryItem(
            category_name=self.root_name,
            category_url=self.root_url,
            parent_id=0,
            category_table=self.category_table,
            category_level=0,
            subcategories=[],
        )

        # ==================================================
        # MAIN CATEGORIES - LEVEL 1
        # ==================================================

        categories = []

        seen_categories = set()

        main_categories = response.xpath(
            '//ul[contains(@class, "tb-megamenu-nav") '
            'and contains(@class, "level-0")]'
            '/li[contains(@class, "level-1")]'
        )

        print(
            "MAIN CATEGORY COUNT:",
            len(main_categories),
            flush=True,
        )

        for main_li in main_categories:

            # --------------------------------------------------
            # MAIN CATEGORY NAME AND URL
            # --------------------------------------------------

            main_name = main_li.xpath("normalize-space(./a[1])").get()

            main_url = main_li.xpath("./a[1]/@href").get()

            if not main_name or not main_url:
                continue

            main_name = main_name.strip()

            # --------------------------------------------------
            # SKIP BRANDS
            # --------------------------------------------------

            if main_name.lower() == "brands":
                print(
                    "SKIPPING CATEGORY:",
                    main_name,
                    flush=True,
                )
                continue

            main_url = response.urljoin(main_url)

            # --------------------------------------------------
            # DUPLICATE CHECK - MAIN CATEGORY
            # --------------------------------------------------

            main_key = (main_name.lower(), main_url)

            if main_key in seen_categories:
                continue

            seen_categories.add(main_key)

            print()
            print("============================================")
            print("MAIN CATEGORY:", main_name)
            print("URL:", main_url)
            print("PARENT ID:", self.root_id)

            # ==================================================
            # SUBCATEGORIES - LEVEL 2
            # ==================================================

            subcategories = []

            seen_subcategories = set()

            # Find level 2 category links.
            # Example: Face, Eye, Cheek, Lip.

            sub_category_links = main_li.xpath(
                './/div[contains(@class, "views-field-parent-name")]'
                '//span[contains(@class, "field-content")]/a'
            )

            print(
                "SUBCATEGORY COUNT:",
                len(sub_category_links),
                flush=True,
            )

            for sub_link in sub_category_links:

                # --------------------------------------------------
                # SUBCATEGORY NAME AND URL
                # --------------------------------------------------

                sub_name = sub_link.xpath("normalize-space(.)").get()

                sub_url = sub_link.xpath("./@href").get()

                if not sub_name or not sub_url:
                    continue

                sub_name = sub_name.strip()
                sub_url = response.urljoin(sub_url)

                # --------------------------------------------------
                # DUPLICATE CHECK - SUBCATEGORY
                # --------------------------------------------------

                sub_key = (sub_name.lower(), sub_url)

                if sub_key in seen_subcategories:
                    continue

                seen_subcategories.add(sub_key)

                print()
                print("--------------------------------------------")
                print("SUB CATEGORY:", sub_name)
                print("URL:", sub_url)

                # ==================================================
                # SUB-SUBCATEGORIES - LEVEL 3
                # ==================================================

                sub_subcategories = []

                seen_sub_subcategories = set()

                # Find the nearest Views row containing
                # the current level 2 category.

                parent_row = sub_link.xpath(
                    'ancestor::div[contains(concat(" ", '
                    'normalize-space(@class), " "), " views-row ")][1]'
                )

                # Extract level 3 links from that row only.

                sub_sub_links = parent_row.xpath(
                    './/div[contains(@class, "views-field-view")]'
                    '//div[contains(@class, "view-product-category-menu")]'
                    '//div[contains(@class, "views-field-name")]'
                    '//span[contains(@class, "field-content")]/a'
                )

                print(
                    "SUB-SUBCATEGORY COUNT:",
                    len(sub_sub_links),
                    flush=True,
                )

                for sub_sub_link in sub_sub_links:

                    # --------------------------------------------------
                    # SUB-SUBCATEGORY NAME AND URL
                    # --------------------------------------------------

                    sub_sub_name = sub_sub_link.xpath("normalize-space(.)").get()

                    sub_sub_url = sub_sub_link.xpath("./@href").get()

                    if not sub_sub_name or not sub_sub_url:
                        continue

                    sub_sub_name = sub_sub_name.strip()
                    sub_sub_url = response.urljoin(sub_sub_url)

                    # --------------------------------------------------
                    # DUPLICATE CHECK - LEVEL 3
                    # --------------------------------------------------

                    sub_sub_key = (
                        sub_sub_name.lower(),
                        sub_sub_url,
                    )

                    if sub_sub_key in seen_sub_subcategories:
                        continue

                    seen_sub_subcategories.add(sub_sub_key)

                    print(
                        "    SUB-SUB CATEGORY:",
                        sub_sub_name,
                        flush=True,
                    )

                    print(
                        "    URL:",
                        sub_sub_url,
                        flush=True,
                    )

                    # --------------------------------------------------
                    # ADD LEVEL 3 CATEGORY
                    # --------------------------------------------------

                    sub_subcategories.append(
                        {
                            "sub_sub_category_name": sub_sub_name,
                            "sub_sub_category_url": sub_sub_url,
                            "sub_sub_category_level": 3,
                        }
                    )

                # ==================================================
                # ADD LEVEL 2 CATEGORY
                # ==================================================

                subcategories.append(
                    {
                        "sub_category_name": sub_name,
                        "sub_category_url": sub_url,
                        "sub_category_level": 2,
                        "sub_subcategories": sub_subcategories,
                    }
                )

            # ==================================================
            # ADD MAIN CATEGORY
            # ==================================================

            categories.append(
                {
                    "category_name": main_name,
                    "category_url": main_url,
                    "category_level": 1,
                    "subcategories": subcategories,
                }
            )

            # ==================================================
            # SEND MAIN CATEGORY TO PIPELINE
            # ==================================================

            print()
            print("SENDING CATEGORY TO PIPELINE:", main_name)

            print(
                "SUBCATEGORY COUNT:",
                len(subcategories),
                flush=True,
            )

            yield CategoryItem(
                category_name=main_name,
                category_url=main_url,
                parent_id=self.root_id,
                category_table=self.category_table,
                category_level=1,
                subcategories=subcategories,
            )

        print()
        print("############################################")
        print("BEAUTY DIARY CATEGORY EXTRACTION COMPLETED")
        print("############################################")
