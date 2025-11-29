import pytest
import app as app_module
import json


@pytest.fixture
def client():
    """Create a test client and clear entries before each test."""
    app_module.app.config['TESTING'] = True
    with app_module.app.test_client() as client:
        # Clear entries before each test
        app_module.entries.clear()
        # Reset next_id
        app_module.next_id = 1
        yield client
    # Cleanup after each test
    app_module.entries.clear()


@pytest.fixture
def sample_entry(client):
    """Add a sample entry for testing."""
    response = client.post('/add', 
        json={'text': 'Test Entry'},
        content_type='application/json'
    )
    return response.get_json()['entry']


class TestIndex:
    """Tests for the index route."""
    
    def test_index_route_returns_200(self, client):
        """Test that index route returns status 200."""
        response = client.get('/')
        assert response.status_code == 200
    
    def test_index_route_returns_html(self, client):
        """Test that index route returns HTML content."""
        response = client.get('/')
        assert b'<!DOCTYPE html>' in response.data or b'<html' in response.data
    
    def test_index_displays_entries(self, client, sample_entry):
        """Test that index page displays added entries."""
        response = client.get('/')
        assert b'Test Entry' in response.data
    
    def test_index_empty_state(self, client):
        """Test that index page shows empty state when no entries."""
        response = client.get('/')
        assert b'No entries yet' in response.data or b'Entry Manager' in response.data


class TestAddEntry:
    """Tests for the add_entry route."""
    
    def test_add_entry_returns_200(self, client):
        """Test that add entry route returns status 200."""
        response = client.post('/add',
            json={'text': 'New Entry'},
            content_type='application/json'
        )
        assert response.status_code == 200
    
    def test_add_entry_returns_json(self, client):
        """Test that add entry route returns JSON response."""
        response = client.post('/add',
            json={'text': 'New Entry'},
            content_type='application/json'
        )
        data = response.get_json()
        assert isinstance(data, dict)
        assert 'success' in data
    
    def test_add_entry_success(self, client):
        """Test that entry is successfully added."""
        response = client.post('/add',
            json={'text': 'New Entry'},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert 'entry' in data
        assert data['entry']['text'] == 'New Entry'
    
    def test_add_entry_creates_id(self, client):
        """Test that added entry has an ID."""
        response = client.post('/add',
            json={'text': 'New Entry'},
            content_type='application/json'
        )
        data = response.get_json()
        assert 'id' in data['entry']
        assert isinstance(data['entry']['id'], int)
    
    def test_add_multiple_entries_increment_id(self, client):
        """Test that multiple entries get incrementing IDs."""
        response1 = client.post('/add',
            json={'text': 'Entry 1'},
            content_type='application/json'
        )
        response2 = client.post('/add',
            json={'text': 'Entry 2'},
            content_type='application/json'
        )
        id1 = response1.get_json()['entry']['id']
        id2 = response2.get_json()['entry']['id']
        assert id2 == id1 + 1
    
    def test_add_empty_entry_fails(self, client):
        """Test that adding empty entry fails."""
        response = client.post('/add',
            json={'text': ''},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is False
        assert 'error' in data
    
    def test_add_whitespace_entry_fails(self, client):
        """Test that adding whitespace-only entry fails."""
        response = client.post('/add',
            json={'text': '   '},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is False
    
    def test_add_entry_with_whitespace_is_trimmed(self, client):
        """Test that whitespace around entry text is trimmed."""
        response = client.post('/add',
            json={'text': '  Trimmed Entry  '},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert data['entry']['text'] == 'Trimmed Entry'
    
    def test_add_entry_with_special_characters(self, client):
        """Test that entries with special characters are handled."""
        special_text = 'Entry with <script>alert("xss")</script> & special chars'
        response = client.post('/add',
            json={'text': special_text},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert data['entry']['text'] == special_text
    
    def test_add_entry_missing_text_field(self, client):
        """Test that missing text field is handled."""
        response = client.post('/add',
            json={},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is False


class TestDeleteEntry:
    """Tests for the delete_entry route."""
    
    def test_delete_entry_returns_200(self, client, sample_entry):
        """Test that delete entry route returns status 200."""
        response = client.post(f'/delete/{sample_entry["id"]}')
        assert response.status_code == 200
    
    def test_delete_entry_returns_json(self, client, sample_entry):
        """Test that delete entry route returns JSON response."""
        response = client.post(f'/delete/{sample_entry["id"]}')
        data = response.get_json()
        assert isinstance(data, dict)
        assert 'success' in data
    
    def test_delete_entry_success(self, client, sample_entry):
        """Test that entry is successfully deleted."""
        response = client.post(f'/delete/{sample_entry["id"]}')
        data = response.get_json()
        assert data['success'] is True
    
    def test_delete_entry_removes_from_list(self, client, sample_entry):
        """Test that deleted entry is removed from entries list."""
        entry_id = sample_entry['id']
        # Verify entry exists
        assert any(e['id'] == entry_id for e in app_module.entries)
        
        # Delete entry
        client.post(f'/delete/{entry_id}')
        
        # Verify entry is removed
        assert not any(e['id'] == entry_id for e in app_module.entries)
    
    def test_delete_nonexistent_entry(self, client):
        """Test that deleting non-existent entry returns success."""
        response = client.post('/delete/999')
        data = response.get_json()
        # Even if entry doesn't exist, the delete operation completes
        assert data['success'] is True
    
    def test_delete_one_entry_preserves_others(self, client):
        """Test that deleting one entry preserves others."""
        # Add multiple entries
        entry1 = client.post('/add',
            json={'text': 'Entry 1'},
            content_type='application/json'
        ).get_json()['entry']
        
        entry2 = client.post('/add',
            json={'text': 'Entry 2'},
            content_type='application/json'
        ).get_json()['entry']
        
        # Delete first entry
        client.post(f'/delete/{entry1["id"]}')
        
        # Verify second entry still exists
        assert any(e['id'] == entry2['id'] for e in app_module.entries)
        assert not any(e['id'] == entry1['id'] for e in app_module.entries)


class TestIntegration:
    """Integration tests combining multiple operations."""
    
    def test_add_and_delete_workflow(self, client):
        """Test complete workflow of adding and deleting entries."""
        # Add entry
        add_response = client.post('/add',
            json={'text': 'Workflow Entry'},
            content_type='application/json'
        )
        entry = add_response.get_json()['entry']
        assert entry is not None
        
        # Delete entry
        delete_response = client.post(f'/delete/{entry["id"]}')
        assert delete_response.get_json()['success'] is True
        
        # Verify entry is gone
        assert not any(e['id'] == entry['id'] for e in app_module.entries)
    
    def test_add_multiple_and_delete_specific(self, client):
        """Test adding multiple entries and deleting a specific one."""
        entries_added = []
        for i in range(3):
            response = client.post('/add',
                json={'text': f'Entry {i+1}'},
                content_type='application/json'
            )
            entries_added.append(response.get_json()['entry'])
        
        # Delete middle entry
        client.post(f'/delete/{entries_added[1]["id"]}')
        
        # Verify correct entries remain
        assert any(e['id'] == entries_added[0]['id'] for e in app_module.entries)
        assert not any(e['id'] == entries_added[1]['id'] for e in app_module.entries)
        assert any(e['id'] == entries_added[2]['id'] for e in app_module.entries)
    
    def test_entries_persist_across_index_calls(self, client):
        """Test that entries persist when accessing index route."""
        # Add entry
        add_response = client.post('/add',
            json={'text': 'Persistent Entry'},
            content_type='application/json'
        )
        entry_id = add_response.get_json()['entry']['id']
        
        # Access index multiple times
        response1 = client.get('/')
        response2 = client.get('/')
        
        # Verify entry appears in both responses
        assert b'Persistent Entry' in response1.data
        assert b'Persistent Entry' in response2.data


class TestEdgeCases:
    """Tests for edge cases and error conditions."""
    
    def test_add_very_long_entry(self, client):
        """Test adding very long entry text."""
        long_text = 'A' * 1000
        response = client.post('/add',
            json={'text': long_text},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert len(data['entry']['text']) == 1000
    
    def test_add_entry_with_unicode(self, client):
        """Test adding entry with unicode characters."""
        unicode_text = '测试 🎉 Тест ñ'
        response = client.post('/add',
            json={'text': unicode_text},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert data['entry']['text'] == unicode_text
    
    def test_add_entry_with_newlines(self, client):
        """Test adding entry with newline characters."""
        multiline_text = 'Line 1\nLine 2\nLine 3'
        response = client.post('/add',
            json={'text': multiline_text},
            content_type='application/json'
        )
        data = response.get_json()
        assert data['success'] is True
        assert '\n' in data['entry']['text']
