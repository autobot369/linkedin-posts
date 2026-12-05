"""Playwright-based HTML → PNG renderer, plus PDF stitcher.

Captures exactly the #linkedin-card element — nothing outside it.

For pdf_carousel: iterates slides via window.showSlide(n) / window.slideCount,
returning one PNG per slide.

Returns list[bytes] — one PNG per image (single-item list for infographic/hook_image).
Returns [] for visual_type == "none".

stitch_pdf(images) → bytes: joins a list of PNG bytes into a single multi-page PDF.
"""
import asyncio
import io

from playwright.async_api import async_playwright


async def render_visual(html: str, visual_type: str) -> list[bytes]:
    """Render HTML to PNG image(s).

    Args:
        html:        Complete HTML string from run_designer_agent().
        visual_type: "pdf_carousel" | "infographic" | "hook_image" | "none"

    Returns:
        List of PNG bytes. pdf_carousel returns one item per slide. [] for none.
    """
    if visual_type == "none" or not html:
        return []

    async with async_playwright() as p:
        browser = await p.chromium.launch()

        # Oversized viewport so nothing gets clipped before we measure the card
        page = await browser.new_page(viewport={"width": 1440, "height": 1440})

        # Load and wait for Tailwind CDN + any JS to settle
        await page.set_content(html, wait_until="networkidle")

        card = page.locator("#linkedin-card")

        # Snap viewport to the card's natural size
        box = await card.bounding_box()
        if box:
            await page.set_viewport_size({
                "width": int(box["width"]),
                "height": int(box["height"]),
            })

        images: list[bytes] = []

        if visual_type == "pdf_carousel":
            slide_count = await page.evaluate(
                "typeof slideCount !== 'undefined' ? slideCount : "
                "document.querySelectorAll('[data-slide]').length"
            )
            slide_count = int(slide_count) if slide_count else 1

            await page.evaluate("""
                window.showSlide = function(n) {
                    document.querySelectorAll('[data-slide]').forEach(function(el) {
                        var isTarget = el.getAttribute('data-slide') == String(n);
                        el.style.display = isTarget ? 'flex' : 'none';
                    });
                };
                window.showSlide(1);
            """)

            for i in range(1, slide_count + 1):
                await page.evaluate(f"showSlide({i})")
                await page.wait_for_timeout(150)
                images.append(await card.screenshot(type="png"))
        else:
            # infographic, hook_image — single frame
            images.append(await card.screenshot(type="png"))

        await browser.close()
        return images


def stitch_pdf(png_bytes_list: list[bytes]) -> bytes:
    """Stitch a list of PNG byte blobs into a single multi-page PDF.

    Args:
        png_bytes_list: list of PNG bytes, one per slide.

    Returns:
        PDF as bytes.
    """
    from PIL import Image

    imgs = [Image.open(io.BytesIO(b)).convert("RGB") for b in png_bytes_list]
    buf = io.BytesIO()
    imgs[0].save(buf, format="PDF", save_all=True, append_images=imgs[1:])
    buf.seek(0)
    return buf.getvalue()
