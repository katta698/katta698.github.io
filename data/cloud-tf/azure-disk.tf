variable "resource_group_name" { type = string }

resource "azurerm_managed_disk" "example" {
  name                 = "example-disk"
  resource_group_name  = var.resource_group_name
  location             = "East US"
  storage_account_type = "StandardSSD_LRS"
  create_option        = "Empty"
  disk_size_gb         = 128
}
