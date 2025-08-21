# 🔗 n8n Integration Guide

Comprehensive guide for integrating the Python PDF OCR with AI Analysis service into n8n workflows. This service is designed as a **drop-in replacement** for Excel-based processors.

## 📋 Table of Contents

- [Overview](#-overview)
- [Quick Setup](#-quick-setup)
- [HTTP Request Node Configuration](#-http-request-node-configuration)
- [Response Format Compatibility](#-response-format-compatibility)
- [Complete Workflow Examples](#-complete-workflow-examples)
- [Authentication & Security](#-authentication--security)
- [Error Handling](#-error-handling)
- [Performance Optimization](#-performance-optimization)
- [Monitoring & Debugging](#-monitoring--debugging)
- [Troubleshooting](#-troubleshooting)

## 📖 Overview

### What This Integration Provides

The OCR API service integrates seamlessly with n8n to provide:

- **PDF Text Extraction** - Convert any PDF document to structured text
- **AI Business Analysis** - Automatic extraction of financial metrics and insights
- **Excel Processor Compatibility** - Same response format as existing Excel processors
- **Real-time Processing** - Immediate results via HTTP API
- **Multiple Input Methods** - File upload, base64 data, or URL processing

### Workflow Compatibility

✅ **Direct Replacement** - Replace Excel processor nodes with OCR API calls  
✅ **Same Database Schema** - No changes needed to Google Sheets or Supabase  
✅ **Same Response Fields** - `metrics`, `meta`, `rows`, `run_id` all preserved  
✅ **Enhanced Capabilities** - Process PDFs, invoices, reports, contracts  

## 🚀 Quick Setup

### 1. Service Deployment

First, ensure your OCR service is deployed and accessible:

```bash
# Local development
python app.py
# Service available at: http://localhost:5000

# Production deployment
# Service available at: https://your-domain.com
```

### 2. Test Service Connectivity

```bash
curl https://your-ocr-service.com/health
```

Expected response:
```json
{
  "status": "healthy",
  "components": {
    "ocr_service": "healthy",
    "ai_analysis": "healthy"
  }
}
```

### 3. Basic n8n HTTP Request Configuration

| Setting | Value |
|---------|-------|
| **Method** | POST |
| **URL** | `https://your-ocr-service.com/ocr/process` |
| **Content Type** | `application/json` |
| **Timeout** | 300 seconds (for large PDFs) |

## 🔧 HTTP Request Node Configuration

### Standard File Processing

#### Configuration
```json
{
  "method": "POST",
  "url": "https://your-ocr-service.com/ocr/process",
  "headers": {
    "Content-Type": "application/json"
  },
  "body": {
    "base64_data": "{{$node['Read Binary File'].binary}}",
    "filename": "{{$node['Read Binary File'].fileName}}",
    "include_images": false
  },
  "options": {
    "timeout": 300000,
    "retry": {
      "enabled": true,
      "maxRetries": 3
    }
  }
}
```

#### Alternative: Direct File Upload
```json
{
  "method": "POST",
  "url": "https://your-ocr-service.com/ocr/process",
  "contentType": "multipart-form-data",
  "bodyParameters": {
    "file": "{{$node['Read Binary File'].binary}}",
    "include_images": "false"
  }
}
```

### URL-Based Processing

For processing PDFs from external URLs:

```json
{
  "method": "POST", 
  "url": "https://your-ocr-service.com/ocr/process-url",
  "headers": {
    "Content-Type": "application/json"
  },
  "body": {
    "url": "{{$node['Previous'].pdf_url}}",
    "include_images": false
  }
}
```

### Text-Only Analysis

For analyzing pre-extracted text:

```json
{
  "method": "POST",
  "url": "https://your-ocr-service.com/ocr/analyze-text", 
  "headers": {
    "Content-Type": "application/json"
  },
  "body": {
    "text": "{{$node['Previous'].extracted_text}}",
    "run_id": "{{$node['Previous'].custom_id}}"
  }
}
```

## 📊 Response Format Compatibility

### Excel Processor vs OCR API Response

The OCR API maintains **100% compatibility** with Excel processor outputs:

| Field | Excel Processor | OCR API | Description |
|-------|----------------|---------|-------------|
| `success` | ✅ | ✅ | Processing success flag |
| `filename` | ✅ | ✅ | Source file name |
| `results` | ✅ | ✅ | Processing results and metadata |
| `metrics` | ✅ | ✅ | Business metrics (revenue, deals, AOV) |
| `meta` | ✅ | ✅ | AI insights and analysis |
| `rows` | ✅ | ✅ | Number of data rows processed |
| `run_id` | ✅ | ✅ | Unique processing identifier |

### Enhanced Response Fields

The OCR API provides additional fields not available in Excel processors:

```json
{
  "success": true,
  "filename": "invoice.pdf",
  "file_size": 245760,
  "processed_at": "2024-01-15T10:30:00Z",
  
  "results": {
    "extracted_text": "Full PDF text content...",
    "confidence": 0.95,
    "processing_time": "4.2s",
    "ocr_time": "3.1s",
    "ai_time": "1.1s", 
    "total_pages": 2,
    "pages": [
      {
        "page_number": 1,
        "markdown": "# Page 1 Content..."
      }
    ]
  },
  
  "metrics": {
    "total_revenue": 15750.00,
    "deals_won": 3,
    "aov": 5250.00
  },
  
  "meta": {
    "insights": [
      "Strong Q4 performance with 3 completed deals",
      "Average order value increased by 15%"
    ],
    "confidence_score": 0.92,
    "data_quality": "high",
    "analysis_summary": "Positive business performance indicators"
  },
  
  "rows": 45,
  "run_id": "ocr-analysis-1703234567"
}
```

## 📋 Complete Workflow Examples

### Example 1: PDF Invoice Processing

#### Workflow Steps:
1. **File Trigger** - Monitor folder for new PDFs
2. **Read Binary File** - Load PDF content  
3. **HTTP Request** - Process with OCR API
4. **Set Node** - Extract business metrics
5. **Google Sheets** - Log results
6. **Slack** - Send notification

#### HTTP Request Node:
```json
{
  "method": "POST",
  "url": "{{$parameter['ocr_service_url']}}/ocr/process",
  "headers": {
    "Content-Type": "application/json"
  },
  "body": {
    "base64_data": "{{$node['Read Binary File'].binary}}",
    "filename": "{{$node['Read Binary File'].fileName}}",
    "include_images": false
  }
}
```

#### Set Node (Extract Metrics):
```json
{
  "revenue": "{{$node['HTTP Request'].metrics.total_revenue}}",
  "deals": "{{$node['HTTP Request'].metrics.deals_won}}", 
  "aov": "{{$node['HTTP Request'].metrics.aov}}",
  "insights": "{{$node['HTTP Request'].meta.insights.join('; ')}}",
  "confidence": "{{$node['HTTP Request'].meta.confidence_score}}",
  "processing_time": "{{$node['HTTP Request'].results.processing_time}}",
  "run_id": "{{$node['HTTP Request'].run_id}}",
  "filename": "{{$node['HTTP Request'].filename}}"
}
```

### Example 2: Batch Document Analysis

#### Workflow for Multiple Documents:
```json
{
  "name": "Batch PDF Analysis",
  "nodes": [
    {
      "name": "Schedule Trigger",
      "type": "n8n-nodes-base.scheduleTrigger",
      "parameters": {
        "triggerTimes": {
          "item": [
            {
              "mode": "everyHour"
            }
          ]
        }
      }
    },
    {
      "name": "List Files",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "{{$parameter['file_server']}}/api/files/pending",
        "method": "GET"
      }
    },
    {
      "name": "Process Each File",
      "type": "n8n-nodes-base.splitInBatches",
      "parameters": {
        "batchSize": 5
      }
    },
    {
      "name": "OCR Processing",
      "type": "n8n-nodes-base.httpRequest", 
      "parameters": {
        "url": "{{$parameter['ocr_service_url']}}/ocr/process-url",
        "method": "POST",
        "headers": {
          "Content-Type": "application/json"
        },
        "body": {
          "url": "{{$node['Process Each File'].file_url}}",
          "include_images": false
        }
      }
    },
    {
      "name": "Store Results",
      "type": "n8n-nodes-base.supabase",
      "parameters": {
        "operation": "insert",
        "table": "ocr_results",
        "data": {
          "filename": "{{$node['OCR Processing'].filename}}",
          "revenue": "{{$node['OCR Processing'].metrics.total_revenue}}",
          "deals": "{{$node['OCR Processing'].metrics.deals_won}}", 
          "insights": "{{JSON.stringify($node['OCR Processing'].meta.insights)}}",
          "run_id": "{{$node['OCR Processing'].run_id}}"
        }
      }
    }
  ]
}
```

### Example 3: Real-time Webhook Processing

#### Webhook → OCR → Database Pipeline:

```json
{
  "name": "Real-time PDF Processing",
  "nodes": [
    {
      "name": "Webhook",
      "type": "n8n-nodes-base.webhook",
      "parameters": {
        "path": "process-pdf",
        "responseMode": "responseNode"
      }
    },
    {
      "name": "OCR Analysis",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "{{$parameter['ocr_service_url']}}/ocr/process",
        "method": "POST", 
        "headers": {
          "Content-Type": "application/json"
        },
        "body": {
          "base64_data": "{{$node['Webhook'].body.pdf_data}}",
          "filename": "{{$node['Webhook'].body.filename}}",
          "include_images": false
        }
      }
    },
    {
      "name": "Validate Results",
      "type": "n8n-nodes-base.if",
      "parameters": {
        "conditions": {
          "boolean": [
            {
              "value1": "{{$node['OCR Analysis'].success}}",
              "value2": true
            }
          ]
        }
      }
    },
    {
      "name": "Success Response",
      "type": "n8n-nodes-base.respondToWebhook",
      "parameters": {
        "statusCode": 200,
        "body": {
          "success": true,
          "message": "PDF processed successfully",
          "run_id": "{{$node['OCR Analysis'].run_id}}",
          "metrics": "{{$node['OCR Analysis'].metrics}}"
        }
      }
    }
  ]
}
```

## 🔐 Authentication & Security

### API Key Configuration

If implementing API key authentication:

```json
{
  "headers": {
    "Content-Type": "application/json",
    "Authorization": "Bearer {{$parameter['ocr_api_key']}}"
  }
}
```

### Secure Configuration Management

1. **Use n8n Parameters** for sensitive data:
   - Service URLs
   - API keys  
   - Database credentials

2. **Environment Variables**:
   ```bash
   N8N_OCR_SERVICE_URL=https://your-ocr-service.com
   N8N_OCR_API_KEY=your_secure_api_key
   ```

3. **IP Whitelisting**: Restrict OCR service access to n8n server IPs

### SSL/TLS Requirements

- Always use HTTPS for production integrations
- Validate SSL certificates
- Consider certificate pinning for enhanced security

## 🔄 Error Handling

### Standard Error Response Format

```json
{
  "success": false,
  "error": "Error description",
  "timestamp": "2024-01-15T10:30:00Z",
  "run_id": "failed-analysis-1234567890"
}
```

### n8n Error Handling Configuration

#### 1. Retry Configuration
```json
{
  "retry": {
    "enabled": true,
    "maxRetries": 3,
    "retryInterval": 5000
  }
}
```

#### 2. Error Workflow Branch
```json
{
  "name": "Handle OCR Error",
  "type": "n8n-nodes-base.if",
  "parameters": {
    "conditions": {
      "boolean": [
        {
          "value1": "{{$node['OCR Processing'].success}}",
          "value2": false
        }
      ]
    }
  }
}
```

#### 3. Fallback Processing
```json
{
  "name": "Fallback Handler",
  "type": "n8n-nodes-base.set",
  "parameters": {
    "values": {
      "boolean": [
        {
          "name": "success",
          "value": false
        }
      ],
      "string": [
        {
          "name": "error_message", 
          "value": "{{$node['OCR Processing'].error || 'Unknown error'}}"
        },
        {
          "name": "status",
          "value": "failed"
        }
      ],
      "number": [
        {
          "name": "total_revenue",
          "value": 0
        },
        {
          "name": "deals_won", 
          "value": 0
        }
      ]
    }
  }
}
```

### Common Error Scenarios

| Error Type | HTTP Code | Handling Strategy |
|------------|-----------|-------------------|
| Invalid file format | 422 | Skip file, log error |
| File too large | 413 | Compress or split file |
| API quota exceeded | 429 | Implement backoff, retry later |
| Service unavailable | 503 | Use fallback service or queue |
| Timeout | 408 | Increase timeout, retry smaller chunks |

## ⚡ Performance Optimization

### Request Optimization

#### 1. Parallel Processing
```json
{
  "name": "Parallel OCR Processing",
  "type": "n8n-nodes-base.splitInBatches",
  "parameters": {
    "batchSize": 3,
    "options": {
      "parallel": true
    }
  }
}
```

#### 2. Conditional Processing
```json
{
  "name": "Check File Size",
  "type": "n8n-nodes-base.if",
  "parameters": {
    "conditions": {
      "number": [
        {
          "value1": "{{$node['Read Binary File'].binary.length}}",
          "operation": "smaller",
          "value2": 16777216
        }
      ]
    }
  }
}
```

#### 3. Caching Strategy
```json
{
  "name": "Check Cache",
  "type": "n8n-nodes-base.redis",
  "parameters": {
    "operation": "get",
    "key": "ocr_{{hash($node['Read Binary File'].binary)}}"
  }
}
```

### Response Processing Optimization

#### Extract Only Required Fields:
```json
{
  "name": "Extract Key Metrics",
  "type": "n8n-nodes-base.set",
  "parameters": {
    "values": {
      "number": [
        {
          "name": "revenue",
          "value": "{{$node['OCR'].metrics.total_revenue}}"
        }
      ],
      "string": [
        {
          "name": "primary_insight",
          "value": "{{$node['OCR'].meta.insights[0] || 'No insights available'}}"
        }
      ]
    }
  }
}
```

## 📊 Monitoring & Debugging

### Workflow Monitoring

#### 1. Add Timing Measurements
```json
{
  "name": "Start Timer",
  "type": "n8n-nodes-base.set",
  "parameters": {
    "values": {
      "string": [
        {
          "name": "start_time",
          "value": "{{$now}}"
        }
      ]
    }
  }
}
```

```json
{
  "name": "Calculate Duration",
  "type": "n8n-nodes-base.set", 
  "parameters": {
    "values": {
      "number": [
        {
          "name": "duration_ms",
          "value": "{{$now - $node['Start Timer'].start_time}}"
        }
      ]
    }
  }
}
```

#### 2. Log Processing Results
```json
{
  "name": "Log Results",
  "type": "n8n-nodes-base.httpRequest",
  "parameters": {
    "url": "{{$parameter['logging_service']}}/api/logs",
    "method": "POST",
    "body": {
      "workflow": "pdf_processing",
      "filename": "{{$node['OCR'].filename}}",
      "success": "{{$node['OCR'].success}}",
      "processing_time": "{{$node['OCR'].results.processing_time}}",
      "revenue_extracted": "{{$node['OCR'].metrics.total_revenue}}",
      "timestamp": "{{$now}}"
    }
  }
}
```

### Health Check Integration

#### Workflow Health Monitoring:
```json
{
  "name": "Health Check",
  "type": "n8n-nodes-base.httpRequest",
  "parameters": {
    "url": "{{$parameter['ocr_service_url']}}/health",
    "method": "GET",
    "options": {
      "timeout": 10000
    }
  }
}
```

### Performance Metrics Tracking

Track these key metrics in your workflows:

- **Processing time per document**
- **Success/failure rates** 
- **Average file size processed**
- **API response times**
- **Error types and frequencies**

## 🔧 Troubleshooting

### Common Integration Issues

#### 1. Connection Timeouts
**Symptom:** Request timeout after 60 seconds  
**Solution:** 
```json
{
  "options": {
    "timeout": 300000
  }
}
```

#### 2. Base64 Encoding Issues
**Symptom:** Invalid base64 data error  
**Solution:** Verify file reading configuration:
```json
{
  "name": "Read Binary File",
  "parameters": {
    "dataMode": "binary"
  }
}
```

#### 3. Large File Processing
**Symptom:** Memory errors or timeouts  
**Solutions:**
- Compress PDFs before processing
- Use URL-based processing for large files
- Implement file chunking

#### 4. Response Format Mismatch
**Symptom:** Missing expected fields in response  
**Solution:** Add response validation:
```json
{
  "name": "Validate Response",
  "type": "n8n-nodes-base.if",
  "parameters": {
    "conditions": {
      "boolean": [
        {
          "value1": "{{$node['OCR'].success && $node['OCR'].metrics}}",
          "value2": true
        }
      ]
    }
  }
}
```

### Debug Workflow Template

```json
{
  "name": "Debug OCR Integration",
  "nodes": [
    {
      "name": "Test Health",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "{{$parameter['ocr_service_url']}}/health"
      }
    },
    {
      "name": "Test Small File",
      "type": "n8n-nodes-base.httpRequest",
      "parameters": {
        "url": "{{$parameter['ocr_service_url']}}/ocr/process",
        "method": "POST",
        "body": {
          "base64_data": "{{$parameter['test_pdf_base64']}}",
          "filename": "test.pdf"
        }
      }
    },
    {
      "name": "Analyze Response",
      "type": "n8n-nodes-base.set",
      "parameters": {
        "values": {
          "string": [
            {
              "name": "response_structure",
              "value": "{{JSON.stringify(Object.keys($node['Test Small File']))}}"
            }
          ]
        }
      }
    }
  ]
}
```

### Getting Support

For integration support:

1. **Check Service Health**: `/health` endpoint
2. **Review Logs**: Check n8n execution logs
3. **Test with curl**: Validate API directly
4. **Use Debug Nodes**: Add debug output between steps
5. **Check Documentation**: Review API docs for changes

### Performance Benchmarks

Expected performance in n8n workflows:

| Document Size | Processing Time | Success Rate |
|---------------|----------------|--------------|
| 1-2 pages | 5-10s | 98%+ |
| 3-10 pages | 10-20s | 95%+ |
| 10+ pages | 20-40s | 90%+ |

---

**For additional integration support, please refer to the main [README.md](README.md) or contact the development team.**