from torchvision import transforms


def make_evaluation_transform(image_size: int, mean, std):
    """Deterministic resize/crop and normalization shared by evaluation and inference."""
    return transforms.Compose([
        transforms.Resize(int(image_size * 1.14)),
        transforms.CenterCrop(image_size),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std),
    ])
