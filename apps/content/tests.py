from rest_framework.test import APITestCase

from apps.content.models import SEOMetadata, Testimonial


class PublicContentTests(APITestCase):
    def test_only_approved_genuine_reviews_are_public(self):
        Testimonial.objects.create(customer_name="Genuine", quote="Approved", is_approved=True)
        Testimonial.objects.create(customer_name="Demo", quote="Seed", is_approved=True, is_demo=True)
        Testimonial.objects.create(customer_name="Pending", quote="Awaiting approval")
        response = self.client.get("/api/v1/content/testimonials/")
        self.assertEqual([item["customer_name"] for item in response.data["results"]], ["Genuine"])

    def test_page_metadata_can_be_retrieved_by_exact_path(self):
        SEOMetadata.objects.create(page_path="/about", title="About Paris", description="About our store")
        SEOMetadata.objects.create(page_path="/contact", title="Contact Paris")
        result = self.client.get("/api/v1/content/seo/", {"page_path": "/about"}).data["results"]
        self.assertEqual([item["title"] for item in result], ["About Paris"])
