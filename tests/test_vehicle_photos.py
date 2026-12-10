"""Photo matches use general make/model names and retain image permissions."""
import unittest
from unittest.mock import patch

from backend.vehicle_specs import lookup_photo, model_names


def photo(title, *, license_name='CC BY 4.0', host='upload.wikimedia.org'):
    return {'title': 'File:' + title, 'imageinfo': [{
        'mime': 'image/jpeg', 'thumburl': 'https://' + host + '/example.jpg',
        'descriptionurl': 'https://commons.wikimedia.org/wiki/File:Example.jpg',
        'extmetadata': {'LicenseShortName': {'value': license_name},
                        'Artist': {'value': 'Example author'},
                        'LicenseUrl': {'value': 'https://creativecommons.org/licenses/by/4.0'}}}]}


class VehiclePhotos(unittest.TestCase):
    def tearDown(self):
        lookup_photo.cache_clear()

    def test_catalog_drivetrain_and_trim_keep_model_identity(self):
        self.assertEqual(model_names('CX-5 AWD'), ['CX-5'])
        self.assertEqual(model_names('Accord Hybrid EX-L'), ['Accord Hybrid EX-L', 'Accord Hybrid'])
        self.assertEqual(model_names('M2 Coupe'), ['M2 Coupe', 'M2'])

    def test_general_model_front_view_accepts_trim_suffix_and_other_years(self):
        pages = {
            '1': photo('2019 Mazda CX-5 front.jpg', license_name='All rights reserved'),
            '2': photo('2020 Mazda CX-5 rear.jpg'),
            '3': photo('2020 Mazda CX-50 front.jpg'),
            '4': photo('2020 Mazda CX-5 front.jpg', host='example.invalid'),
            '5': photo('2020 Mazda CX-5 front.jpg', license_name='All rights reserved'),
            '6': photo('2020 Mazda CX-5 interior.jpg'),
            '8': photo('2020 Mazda CX-5 rear interior.jpg'),
            '7': photo('Mazda CX-5 2020 front left 03-12-2023.jpg', host='thumb.wikimedia.org'),
        }
        with patch('backend.vehicle_specs.get_json', return_value={'query': {'pages': pages}}):
            result = lookup_photo(2020, 'Mazda', 'CX-5 AWD')
        self.assertEqual(result.image_url, 'https://thumb.wikimedia.org/example.jpg')

    def test_missing_matching_model_returns_no_substitute(self):
        with patch('backend.vehicle_specs.get_json', return_value={'query': {'pages': {
            '1': photo('2020 Nissan Altima front.jpg'),
            '2': photo('Nissan Altima front.jpg')
        }}}):
            self.assertIsNone(lookup_photo(2020, 'Nissan', 'Sentra'))
