resource "google_compute_disk" "example" {
  name = "example-disk"
  type = "pd-balanced"
  zone = "us-central1-a"
  size = 100
}
